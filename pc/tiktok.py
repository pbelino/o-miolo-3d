"""TikTok (Display API, Login Kit para desktop) -> linhas para o metricas.py

Lê pc/segredos.json: tiktok_client_key, tiktok_client_secret (do app em developers.tiktok.com, modo Sandbox).
1ª vez: abre o navegador para você autorizar; o token fica em pc/token_tiktok.json (fora do Git).
O token de acesso vale 24 h e é renovado sozinho pelo refresh token (que vale 1 ano).
"""
# ---------------------------------------------------------------------------------------------
# FLUXO OAuth "desktop" com PKCE (como funciona o login)
#  1. Geramos um segredo aleatório (verificador) e o hash dele (desafio).
#  2. Abrimos o navegador em tiktok.com/.../authorize com o desafio; você entra e autoriza.
#  3. O TikTok redireciona para o REDIRECT com ?code=... na URL.
#  4. Trocamos o `code` + verificador por um access_token (POST /oauth/token/). O verificador prova que
#     quem pediu o login é o mesmo programa que está trocando o código.
#  5. Guardamos o token em token_tiktok.json e, quando vencer, usamos o refresh_token para renovar.
# Funções com "_" no começo são "privadas" (uso interno deste arquivo).
# ---------------------------------------------------------------------------------------------
import hashlib
import http.server        # servidor HTTP mínimo da biblioteca padrão (HttpListener do .NET)
import json
import os
import secrets            # aleatório seguro para criptografia (RandomNumberGenerator)
import time
import urllib.parse
import webbrowser         # abre uma URL no navegador padrão (Process.Start(url))
from pathlib import Path

import requests

PC = Path(__file__).resolve().parent
SEGREDOS = PC / 'segredos.json'
TOKEN = PC / 'token_tiktok.json'
PORTA = 3455
REDIRECT_PADRAO = f'http://localhost:{PORTA}/callback/'   # o mesmo endereço cadastrado no Login Kit (Desktop)
ESCOPOS = 'user.info.basic,video.list,video.upload'   # video.upload = mandar vídeo para os rascunhos (posta.py)
API = 'https://open.tiktokapis.com/v2'


def _segredos():
    """(client_key, client_secret) do segredos.json"""
    s = json.loads(SEGREDOS.read_text(encoding='utf-8'))
    return s['tiktok_client_key'].strip(), s['tiktok_client_secret'].strip()


def _redirect():
    s = json.loads(SEGREDOS.read_text(encoding='utf-8'))
    return s.get('tiktok_redirect', REDIRECT_PADRAO).strip()


def _salvar(dados):
    """Grava o token com a hora em que vence (1 min de margem). time.time() = segundos desde 1970 (Unix time)."""
    dados['expira_em'] = time.time() + dados.get('expires_in', 0) - 60
    TOKEN.write_text(json.dumps(dados, indent=2), encoding='utf-8')
    return dados


def _post_token(**form):
    """POST no endpoint de token (troca de code ou refresh) e devolve o JSON da resposta."""
    resp = requests.post(f'{API}/oauth/token/', data=form, timeout=30,
                         headers={'Content-Type': 'application/x-www-form-urlencoded'})
    try:
        r = resp.json()
    except ValueError:   # resposta que não é JSON (bloqueio, página de erro): mostra o código e o começo
        raise RuntimeError(f'resposta inesperada do TikTok ao renovar o token: HTTP {resp.status_code} {resp.text[:150]!r}')
    if 'access_token' not in r:
        raise RuntimeError(f"TikTok recusou o token: {r.get('error_description') or r}")
    return r


def _autorizar(key, secret):
    if os.environ.get('METRICAS_AUTO'):
        raise RuntimeError('login do TikTok expirou; rode uma vez à mão: py -3.12 pc\\metricas.py')
    """Login no navegador (PKCE): um mini servidor em localhost recebe o 'code' de volta"""
    REDIRECT = _redirect()
    verificador = secrets.token_urlsafe(64)[:96]
    desafio = hashlib.sha256(verificador.encode()).hexdigest()   # o TikTok usa hex (não base64)
    estado = secrets.token_urlsafe(16)
    url = 'https://www.tiktok.com/v2/auth/authorize/?' + urllib.parse.urlencode({
        'client_key': key, 'response_type': 'code', 'scope': ESCOPOS, 'redirect_uri': REDIRECT,
        'state': estado, 'code_challenge': desafio, 'code_challenge_method': 'S256'})

    recebido = {}
    if REDIRECT.startswith('https://'):
        # https em localhost não tem servidor: o navegador mostra erro, e você cola o endereço aqui
        webbrowser.open(url)
        print('  Autorize no navegador. Ele vai cair numa página de erro (normal).')
        colado = input('  Cole aqui o endereço completo da barra do navegador: ').strip()
        recebido.update(urllib.parse.parse_qs(urllib.parse.urlparse(colado).query))
    else:
        # classe declarada dentro da função; herda (`(Base)`) de BaseHTTPRequestHandler. `self` = `this`.
        class Retorno(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                recebido.update(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query))
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                self.wfile.write('<h2>Pronto, pode fechar esta aba.</h2>'.encode())

            def log_message(self, *a):
                pass

        servidor = http.server.HTTPServer(('localhost', PORTA), Retorno)
        print('  abrindo o navegador para autorizar o TikTok...')
        webbrowser.open(url)
        while 'code' not in recebido and 'error' not in recebido:
            servidor.handle_request()
        servidor.server_close()
    if 'error' in recebido:
        raise RuntimeError(f"autorização negada: {recebido.get('error_description', recebido['error'])}")
    if recebido.get('state', [''])[0] != estado:
        raise RuntimeError('state diferente na volta do login (tente de novo)')
    return _salvar(_post_token(client_key=key, client_secret=secret, code=recebido['code'][0],
                               grant_type='authorization_code', redirect_uri=REDIRECT,
                               code_verifier=verificador))


def _token():
    key, secret = _segredos()
    if TOKEN.exists():
        t = json.loads(TOKEN.read_text(encoding='utf-8'))
        if not all(e in t.get('scope', '') for e in ESCOPOS.split(',')):
            return _autorizar(key, secret)['access_token']   # token antigo sem alguma permissão nova: login de novo
        if time.time() < t.get('expira_em', 0):
            return t['access_token']
        try:
            return _salvar(_post_token(client_key=key, client_secret=secret, grant_type='refresh_token',
                                       refresh_token=t['refresh_token']))['access_token']
        except RuntimeError:
            pass   # refresh vencido: faz o login de novo
    return _autorizar(key, secret)['access_token']


CAMPOS = 'id,title,video_description,create_time,duration,view_count,like_count,comment_count,share_count'


def tiktok():
    """[{id, titulo, publicado, duracao, views, likes, comentarios, compartilhamentos}]"""
    token = _token()
    linhas, cursor = [], None
    while True:
        corpo = {'max_count': 20, **({'cursor': cursor} if cursor else {})}
        r = requests.post(f'{API}/video/list/', params={'fields': CAMPOS}, json=corpo, timeout=30,
                          headers={'Authorization': f'Bearer {token}'}).json()
        erro = r.get('error', {})
        if erro.get('code') not in (None, 'ok'):
            raise RuntimeError(f"{erro.get('code')}: {erro.get('message')}")
        d = r.get('data', {})
        for v in d.get('videos', []):
            texto = v.get('title') or v.get('video_description') or ''
            linhas.append({'id': v['id'], 'titulo': texto.split('\n')[0][:120],
                           'publicado': time.strftime('%Y-%m-%d', time.localtime(v.get('create_time', 0))),
                           'duracao': v.get('duration'), 'views': v.get('view_count'),
                           'likes': v.get('like_count'), 'comentarios': v.get('comment_count'),
                           'compartilhamentos': v.get('share_count')})
        if not d.get('has_more'):
            return linhas
        cursor = d.get('cursor')
