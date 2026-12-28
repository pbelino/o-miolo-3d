"""Posta um vídeo pronto (final.mp4) no YouTube, Instagram, Facebook e TikTok.

Uso (na pasta HypeVideos, depois de assistir o final.mp4):
    py -3.12 pc\\posta.py videos\\2026-11-20_chips-licenca
    py -3.12 pc\\posta.py videos\\<pasta> --redes instagram,facebook     (só algumas redes)
    py -3.12 pc\\posta.py videos\\<pasta> --forcar                       (posta de novo onde já postou)
    py -3.12 pc\\posta.py videos\\<pasta> --reel-teste                   (Instagram: mostra antes para não seguidores)
    py -3.12 pc\\posta.py videos\\<pasta> --comentar                     (também comenta a pergunta no Instagram/Facebook)
    py -3.12 pc\\posta.py --login                                       (só faz/confere os logins das 4 redes, sem postar)

Na Meta o comentário automático fica DESLIGADO por padrão: ela restringiu o portfólio por "automação" e
comentar via API no próprio post logo após publicar é o tipo de ação que mais parece robô. Comente à mão.

O que vai em cada post sai do roteiro.json do vídeo (veja montar_post()). Depois de postar, grava
pc/postados.json com o id e o link de cada rede por vídeo, para não postar duas vezes.
O postados.json vai para o Git (commit e push no fim): assim o PC e o GitHub Actions (.github/workflows/posta.yml)
sabem o que o outro já postou.
"""
# ---------------------------------------------------------------------------------------------
# COMO O ARQUIVO SE ORGANIZA
#   montar_post()   junta título, legenda, hashtags, comentário e quadro da capa a partir do roteiro.json
#   youtube()       sobe o vídeo, comenta e põe na playlist da série
#   instagram()     cria o Reel em 3 passos (container -> upload -> publicar) e comenta
#   facebook()      mesmo esquema de 3 passos, nos Reels da Página, e comenta
#   tiktok()        manda para os RASCUNHOS do app (o TikTok não audita ferramenta de uso próprio) e copia a legenda para o Ctrl+V
#   main()          lê os argumentos, chama cada rede (uma falha não derruba as outras) e salva pc/postados.json
#
# Upload "resumable" (em pedaços / retomável): em vez de mandar o vídeo junto com os dados num único
# POST, as APIs pedem 1) abrir uma sessão de upload, 2) mandar os bytes do arquivo, 3) confirmar.
# Os tokens e chaves são os mesmos do metricas.py (pc/segredos.json, pc/token_*.json).
# ---------------------------------------------------------------------------------------------
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import requests

import meta      # pc/meta.py: tokens do Instagram e da Página do Facebook
import tiktok    # pc/tiktok.py: token do TikTok

PC = Path(__file__).resolve().parent
RAIZ = PC.parent
VERSAO_GRAPH = 'v21.0'      # versão da API da Meta usada no endereço de upload (rupload)


# ---------- dados do post ----------
def montar_post(pasta):
    """Lê roteiro.json e devolve um dict com tudo que vai nos posts.
    Campos opcionais no roteiro.json (bloco "post") mandam; o resto tem um padrão automático."""
    r = json.loads((pasta / 'roteiro.json').read_text(encoding='utf-8'))
    p = r.get('post', {})                                  # bloco opcional {"titulo_youtube": ..., "comentario": ..., ...}
    legenda = p.get('legenda') or r.get('legenda_post') or (pasta / 'legenda_post.txt').read_text(encoding='utf-8').strip()
    hashtags = re.findall(r'#(\w+)', legenda)              # Regex.Matches: ['gta6', 'games', ...]

    # Título do YouTube: até a primeira "?" da legenda (o gancho + a pergunta); no máximo 100 caracteres
    # Padrão: "<assunto da legenda>: <pergunta do título>" -> palavra de busca no começo (ex.: "Pane na Microsoft: como cai...")
    arq_titulo = pasta / 'titulo_youtube.txt'               # arquivo próprio (o mesmo usado para postar à mão)
    titulo = arq_titulo.read_text(encoding='utf-8').strip() if arq_titulo.exists() else p.get('titulo_youtube')
    if not titulo:
        assunto = legenda.split(':')[0] if 0 < legenda.find(':') < 60 else ''
        pergunta = r.get('titulo', '')
        if assunto and pergunta and len(assunto) + len(pergunta) < 98:
            titulo = f'{assunto}: {pergunta[0].lower()}{pergunta[1:]}'
        else:
            corte = legenda.find('?')
            titulo = legenda[:corte + 1] if 0 < corte < 100 else (pergunta or legenda[:95])
    titulo = titulo.split(' #')[0][:100]

    # Comentário: a pergunta final do vídeo (texto da última cena)
    comentario = p.get('comentario') or r['cenas'][-1]['texto']

    # Capa: o momento em que aparece o rótulo escolhido como capa (campo "capa" do roteiro), senão o 2º rótulo
    capa_s = p.get('capa_s')
    if capa_s is None:
        rot = r.get('rotulos', [])
        alvo = (r.get('capa') or '').upper()
        achado = next((x for x in rot if alvo and alvo in x['texto'].upper()), None)   # next(...) = FirstOrDefault
        capa_s = (achado or (rot[1] if len(rot) > 1 else {'t': 1.0}))['t'] + 0.8

    return {'titulo': titulo, 'legenda': legenda, 'hashtags': hashtags, 'comentario': comentario,
            'capa_s': round(capa_s, 1), 'serie': p.get('serie'),
            'descricao': legenda + '\n\n#shorts'}


# ---------- YouTube ----------
def youtube_login():
    """Login de GERENCIAR o canal (subir, comentar, playlists). 1ª vez abre o navegador; depois reaproveita o token."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    # Login separado do metricas.py: aqui a permissão é de GERENCIAR o canal (subir, comentar, playlists)
    escopos = ['https://www.googleapis.com/auth/youtube.force-ssl']
    arq = PC / 'token_youtube_posta.json'
    cred = Credentials.from_authorized_user_file(arq, escopos) if arq.exists() else None
    if cred and cred.expired and cred.refresh_token:
        try:
            cred.refresh(Request())
        except Exception:
            cred = None
    if not cred or not cred.valid:
        if os.environ.get('METRICAS_AUTO'):   # GitHub Actions: não há navegador para fazer login
            raise RuntimeError('login do YouTube (postagem) expirou; rode no PC: py -3.12 pc\\posta.py --login '
                               'e cadastre de novo o Secret TOKEN_YOUTUBE_POSTA')
        cred = InstalledAppFlow.from_client_secrets_file(PC / 'client_secret.json', escopos).run_local_server(port=0)
    arq.write_text(cred.to_json(), encoding='utf-8')
    return build('youtube', 'v3', credentials=cred)


def youtube(video, post_):
    from googleapiclient.http import MediaFileUpload
    yt = youtube_login()

    corpo = {
        'snippet': {'title': post_['titulo'], 'description': post_['descricao'], 'tags': post_['hashtags'],
                    'categoryId': '28',                       # 28 = Ciência e tecnologia
                    'defaultLanguage': 'pt-BR', 'defaultAudioLanguage': 'pt-BR'},
        'status': {'privacyStatus': 'public',
                   'selfDeclaredMadeForKids': False,          # "não é conteúdo para crianças"
                   'embeddable': True},
    }
    # MediaFileUpload(resumable=True): a biblioteca do Google faz o upload em pedaços sozinha
    pedido = yt.videos().insert(part='snippet,status', body=corpo,
                                media_body=MediaFileUpload(str(video), mimetype='video/mp4', resumable=True))
    resp = None
    while resp is None:                                       # cada next_chunk() envia um pedaço
        status, resp = pedido.next_chunk()
        if status:
            print(f'  enviando... {int(status.progress() * 100)}%')
    vid = resp['id']
    if resp.get('status', {}).get('privacyStatus') != 'public':
        print('  aviso: o YouTube não deixou o vídeo público. Confira no Studio e troque para Público.')

    try:   # comentário com a pergunta (fixar é manual: a API não tem essa opção)
        yt.commentThreads().insert(part='snippet', body={'snippet': {
            'videoId': vid, 'topLevelComment': {'snippet': {'textOriginal': post_['comentario']}}}}).execute()
    except Exception as e:
        print(f'  comentário não publicado ({str(e)[:120]})')

    if post_['serie']:   # playlist da série: usa a existente com esse nome ou cria
        # Falha na playlist NÃO derruba o post: o vídeo já está no ar e precisa ir para o postados.json,
        # senão a próxima execução sobe o vídeo de novo (18/12/2026: 409 "alreadyExists" do YouTube aqui).
        try:
            lista = next((p['id'] for p in yt.playlists().list(part='snippet', mine=True, maxResults=50).execute()['items']
                          if p['snippet']['title'] == post_['serie']), None)
            if not lista:
                lista = yt.playlists().insert(part='snippet,status', body={
                    'snippet': {'title': post_['serie']}, 'status': {'privacyStatus': 'public'}}).execute()['id']
            yt.playlistItems().insert(part='snippet', body={'snippet': {
                'playlistId': lista, 'resourceId': {'kind': 'youtube#video', 'videoId': vid}}}).execute()
        except Exception as e:
            print(f"  playlist '{post_['serie']}' não atualizada ({str(e)[:120]}). Confira no Studio.")
    return {'id': vid, 'url': f'https://youtube.com/shorts/{vid}'}


# ---------- Meta: envio dos bytes (usado por Instagram e Facebook) ----------
def enviar_bytes(url, token, video):
    """Upload resumable da Meta: manda o arquivo inteiro num POST para o endereço rupload."""
    dados = video.read_bytes()                                # File.ReadAllBytes
    r = requests.post(url, data=dados, timeout=600, headers={
        'Authorization': f'OAuth {token}', 'offset': '0', 'file_size': str(len(dados))})
    j = r.json()
    if r.status_code >= 400 or j.get('success') is False or 'error' in j:
        raise RuntimeError(f'upload recusado: {j}')
    return j


def post(url, **params):
    """POST na Graph API devolvendo o JSON (erro da Meta vira exceção com a mensagem)."""
    j = requests.post(url, params=params, timeout=60).json()
    if 'error' in j:
        raise RuntimeError(j['error'].get('message', j['error']))
    return j


# ---------- Instagram ----------
def instagram(video, post_, reel_teste=False):
    base, conta, token = meta.conta_instagram(meta.ler_segredos())
    extra = {'trial_params': json.dumps({'graduation_strategy': 'SS_PERFORMANCE'})} if reel_teste else {}
    # 1) container: o "rascunho" do Reel no servidor da Meta  2) bytes do vídeo
    # O upload às vezes responde "ProcessingFailedError" (14 e 18/12/2026) com o mesmo arquivo que o Facebook aceita.
    # Há relato de que esse erro pode ser falso: o vídeo chega e o container termina normalmente. Por isso, depois
    # da recusa, perguntamos ao container antes de desistir. Nada vai ao ar até o media_publish, então tentar
    # de novo com outro container não duplica o post.
    for tentativa in range(1, 4):
        c = post(f'{base}/{conta}/media', media_type='REELS', upload_type='resumable', caption=post_['legenda'],
                 share_to_feed='true', thumb_offset=int(post_['capa_s'] * 1000), access_token=token, **extra)
        cid = c['id']
        recusa = None
        try:
            enviar_bytes(c.get('uri') or f'https://rupload.facebook.com/ig-api-upload/{VERSAO_GRAPH}/{cid}', token, video)
        except (RuntimeError, requests.RequestException) as e:   # recusa da Meta, queda de rede ou resposta que não é JSON
            recusa = e
            print(f'  upload recusado (tentativa {tentativa}/3): {e}\n  conferindo se o vídeo chegou mesmo assim (até 3 min)...')
        # 3) espera o Instagram processar: até ~5 min; depois de uma recusa, até ~3 min
        st = {}
        for _ in range(36 if recusa else 60):
            st = meta.get(f'{base}/{cid}', fields='status_code,status', access_token=token)
            if st.get('status_code') in ('FINISHED', 'ERROR', 'EXPIRED'):
                break
            time.sleep(5)
        if st.get('status_code') == 'FINISHED':
            break
        situacao = f"{st.get('status_code')} ({st.get('status')})"
        if not recusa:
            raise RuntimeError(f'Instagram não processou o vídeo: {situacao}')
        print(f'  o vídeo não chegou: {situacao}')
        if tentativa == 3:
            raise RuntimeError(f'{recusa} | container: {situacao}. Poste este pelo app do Instagram.')
        time.sleep(20)
    mid = post(f'{base}/{conta}/media_publish', creation_id=cid, access_token=token)['id']
    link = meta.get(f'{base}/{mid}', fields='permalink', access_token=token).get('permalink', '')
    if post_.get('comentar_meta'):
        try:
            post(f'{base}/{mid}/comments', message=post_['comentario'], access_token=token)
        except RuntimeError as e:
            print(f'  comentário não publicado ({e})')
    return {'id': mid, 'url': link}


# ---------- Facebook (Reels da Página) ----------
def facebook(video, post_):
    pid, token = meta.token_da_pagina(meta.ler_segredos())
    fb = meta.FB
    ini = post(f'{fb}/{pid}/video_reels', upload_phase='start', access_token=token)       # 1) abre a sessão
    vid = ini['video_id']
    enviar_bytes(ini.get('upload_url') or f'https://rupload.facebook.com/video-upload/{VERSAO_GRAPH}/{vid}',
                 token, video)                                                              # 2) bytes
    post(f'{fb}/{pid}/video_reels', upload_phase='finish', video_id=vid, video_state='PUBLISHED',
         description=post_['legenda'], access_token=token)                                 # 3) publica
    if post_.get('comentar_meta'):
        try:
            post(f'{fb}/{vid}/comments', message=post_['comentario'], access_token=token)
        except RuntimeError as e:
            print(f'  comentário não publicado ({e})')
    return {'id': vid, 'url': f'https://www.facebook.com/reel/{vid}'}


# ---------- TikTok (rascunho no app) ----------
def tiktok_rascunho(video, post_):
    token = tiktok._token()
    tam = video.stat().st_size                                # tamanho em bytes (FileInfo.Length)
    for tentativa in range(1, 4):   # até 3 tentativas: erro 5xx/queda de conexão é falha passageira do TikTok (ex.: 502 em 23/12/2026)
        ini = requests.post(f'{tiktok.API}/post/publish/inbox/video/init/', timeout=30,
                            headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json; charset=UTF-8'},
                            json={'source_info': {'source': 'FILE_UPLOAD', 'video_size': tam,
                                                  'chunk_size': tam, 'total_chunk_count': 1}}).json()
        if ini.get('error', {}).get('code') not in (None, 'ok'):
            raise RuntimeError(f"{ini['error'].get('code')}: {ini['error'].get('message')}")
        try:   # cada tentativa pede um upload_url novo (o antigo pode ter sido "gasto"), então não duplica rascunho
            up = requests.put(ini['data']['upload_url'], data=video.read_bytes(), timeout=600, headers={
                'Content-Type': 'video/mp4', 'Content-Range': f'bytes 0-{tam - 1}/{tam}'})
            codigo, texto = up.status_code, up.text[:200]
        except requests.exceptions.ConnectionError as e:     # conexão caiu no meio do envio: trata como 5xx
            codigo, texto = 599, str(e)[:200]
        if codigo < 300:
            break
        if codigo < 500 or tentativa == 3:                    # 4xx = problema nosso (não adianta repetir) ou acabaram as tentativas
            raise RuntimeError(f'upload recusado ({codigo}): {texto}')
        print(f'  TikTok respondeu {codigo} no upload; nova tentativa em {30 * tentativa} s ({tentativa}/3)...')
        time.sleep(30 * tentativa)                            # espera 30 s, depois 60 s
    pid = ini['data'].get('publish_id')
    status, st = '?', {}
    for _ in range(36):   # acompanha o processamento (até ~3 min): SEND_TO_USER_INBOX = chegou na notificação do app
        time.sleep(5)
        st = requests.post(f'{tiktok.API}/post/publish/status/fetch/', json={'publish_id': pid}, timeout=30,
                           headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json; charset=UTF-8'}).json()
        status = st.get('data', {}).get('status', '?')
        if status in ('SEND_TO_USER_INBOX', 'PUBLISH_COMPLETE', 'FAILED'):
            break
    print(f'  TikTok: {status}' + (f" ({st['data'].get('fail_reason')})" if status == 'FAILED' else ''))
    if status == 'FAILED':
        raise RuntimeError(f"TikTok recusou o vídeo: {st['data'].get('fail_reason')}")
    if status not in ('SEND_TO_USER_INBOX', 'PUBLISH_COMPLETE'):
        # ainda processando (ou status desconhecido): NÃO marca como postado, para dar para rodar de novo sem --forcar
        raise RuntimeError(f'o TikTok não confirmou a entrega em 3 min (status {status}, publish_id {pid}). '
                           'A notificação ainda pode chegar; se não chegar em ~10 min, rode de novo com --redes tiktok')
    print('  O vídeo NÃO aparece em Rascunhos do TikTok Studio (web): chega como NOTIFICAÇÃO no app do celular '
          '(Caixa de entrada), às vezes com alguns minutos de atraso. Toque nela para editar e publicar.')
    texto = f"{post_['titulo']}\n\n{post_['legenda']}"
    try:   # deixa a legenda no Ctrl+V do Windows (clip.exe lê UTF-16)
        subprocess.run('clip', input=texto.encode('utf-16-le'), check=True, shell=True)
        print('  legenda copiada: no app, abra a notificação do rascunho e cole (Ctrl+V / colar).')
    except Exception:
        print('  legenda para colar no app:\n' + texto)
    return {'id': pid, 'url': 'notificação no app do TikTok (celular)'}


# ---------- postados.json no Git ----------
def publicar_postados(nome):
    """Commit + push só do pc/postados.json (o resto do seu trabalho no PC não entra no commit).
    pull --rebase --autostash = traz o que o Actions gravou antes de enviar, guardando e devolvendo suas mudanças."""
    def git(*args):
        return subprocess.run(['git', '-C', str(RAIZ), *args], capture_output=True, text=True)
    git('add', 'pc/postados.json')
    if git('diff', '--cached', '--quiet', '--', 'pc/postados.json').returncode == 0:
        return                                                # nada novo
    r = git('commit', '-m', f'Postados: {nome}', '--', 'pc/postados.json')
    if r.returncode:
        print(f'\npostados.json não foi para o Git ({(r.stderr or r.stdout).strip()[:200]}). Rode: git push')
        return
    git('pull', '--rebase', '--autostash')
    r = git('push')
    print('\npostados.json enviado ao GitHub.' if r.returncode == 0 else
          f'\npostados.json com commit, mas o push falhou ({r.stderr.strip()[:200]}). Rode: git pull --rebase e git push')


# ---------- principal ----------
def logins():
    """--login: faz/confere o login de cada rede SEM postar nada (bom para rodar antes de uma gravação)."""
    testes = {
        'youtube':   lambda: youtube_login().channels().list(part='snippet', mine=True).execute()['items'][0]['snippet']['title'],
        'instagram': lambda: (lambda b, c, t: meta.get(f'{b}/{c}', fields='username', access_token=t)['username'])(
                                  *meta.conta_instagram(meta.ler_segredos())),
        'facebook':  lambda: meta.get(f'{meta.FB}/' + meta.token_da_pagina(meta.ler_segredos())[0], fields='name',
                                      access_token=meta.token_da_pagina(meta.ler_segredos())[1])['name'],
        'tiktok':    lambda: (tiktok._token(), 'ok')[1],
    }
    for rede, teste in testes.items():
        try:
            print(f'  {rede:<10} OK  ({teste()})')
        except Exception as e:
            print(f'  {rede:<10} ERRO: {e}')


def main():
    if '--login' in sys.argv:
        logins()
        return
    # aceita "--redes tiktok" (com espaço) e "--redes=tiktok": junta o valor ao nome antes de separar
    argv, i = [], 1
    while i < len(sys.argv):
        a = sys.argv[i]
        if a == '--redes' and i + 1 < len(sys.argv):
            a, i = f'--redes={sys.argv[i + 1]}', i + 1
        argv.append(a); i += 1
    args = [a for a in argv if not a.startswith('--')]
    if len(args) > 1:
        print(f'Argumentos não entendidos: {args[1:]}. Nada foi postado.'); return
    if not args:
        print(__doc__)
        return
    pasta = (RAIZ / args[0]).resolve() if not Path(args[0]).is_absolute() else Path(args[0])
    video = pasta / 'final.mp4'
    if not video.exists():   # montagem na nuvem: o final.mp4 baixado fica em Vídeos\OMiolo\AAAA-MM\<pasta>.mp4
        guardado = Path.home() / 'Videos' / 'OMiolo' / pasta.name[:7] / f'{pasta.name}.mp4'
        video = guardado if guardado.exists() else video
    if not video.exists():
        print(f'Não achei {pasta / "final.mp4"} nem {guardado}. Rode o monta.py ou salve o final.mp4 baixado lá.')
        return
    opcao = {a.split('=')[0]: (a.split('=') + [''])[1] for a in argv if a.startswith('--')}
    redes = (opcao.get('--redes') or 'youtube,instagram,facebook,tiktok').split(',')

    post_ = montar_post(pasta)
    post_['comentar_meta'] = '--comentar' in opcao          # Instagram/Facebook só comentam se pedir
    print(f"Título: {post_['titulo']}\nComentário: {post_['comentario']}\nCapa em {post_['capa_s']} s\n")

    arq = PC / 'postados.json'                                # {"2026-11-20_chips-licenca": {"youtube": {...}, ...}}
    todos = json.loads(arq.read_text(encoding='utf-8')) if arq.exists() else {}
    feito = todos.setdefault(pasta.name, {})                  # setdefault = pega a chave ou cria vazia (e já guarda no dict)
    funcoes = {
        'youtube':   lambda: youtube(video, post_),
        'instagram': lambda: instagram(video, post_, '--reel-teste' in opcao),
        'facebook':  lambda: facebook(video, post_),
        'tiktok':    lambda: tiktok_rascunho(video, post_),
    }
    for rede in redes:
        rede = rede.strip()
        if rede not in funcoes:
            continue
        if rede in feito and '--forcar' not in opcao:
            print(f'== {rede.upper()} == já postado: {feito[rede]["url"]} (use --forcar para repetir)')
            continue
        print(f'== {rede.upper()} ==')
        try:
            r = funcoes[rede]()
            feito[rede] = {**r, 'quando': dt.datetime.now().isoformat(timespec='minutes')}
            arq.write_text(json.dumps(todos, indent=2, ensure_ascii=False), encoding='utf-8')   # salva a cada rede
            print(f"  OK: {r['url']}")
        except Exception as e:
            print(f'  ERRO: {e}')

    if not os.environ.get('GITHUB_ACTIONS'):   # no Actions, quem grava o postados.json é o próprio workflow
        publicar_postados(pasta.name)

    print(f"\nNo app: comente e fixe a pergunta no Instagram e no Facebook (\"{post_['comentario']}\"),"
          '\nfixe o comentário do YouTube e confira a capa do YouTube.')


if __name__ == '__main__':
    main()
