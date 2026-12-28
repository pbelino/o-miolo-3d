"""Instagram e Facebook (Meta) -> linhas para o metricas.py

Lê pc/segredos.json:
    instagram_token        token do Instagram (IGAA... ou EAA... do login unificado; renovado/trocado aqui)
    meta_app_id / meta_app_secret
    facebook_user_token    (só na 1ª vez) token do Explorador da Graph API; vira facebook_page_token, que não vence
"""
# ---------------------------------------------------------------------------------------------
# COMO FUNCIONA A API DA META ("Graph API")
# Tudo é HTTP GET em https://graph.facebook.com/<id>/<o_que_quero>?campo=...&access_token=...
# A resposta é JSON. Ex.: GET /<id_da_conta>/media -> lista de posts; GET /<id_do_post>/insights -> métricas.
# Não há biblioteca oficial em Python: usamos `requests` direto (como HttpClient + JsonDocument).
# O token (access_token) é a "senha" do app para ler a conta; ele fica só no segredos.json do seu PC.
# ---------------------------------------------------------------------------------------------
import datetime as dt
import json
from pathlib import Path

import requests   # pip install requests  (equivale ao HttpClient do C#)

PC = Path(__file__).resolve().parent
SEGREDOS = PC / 'segredos.json'
IG = 'https://graph.instagram.com'
FB = 'https://graph.facebook.com'


# ---------- utilidades ----------
def ler_segredos():
    """segredos.json -> dict"""
    return json.loads(SEGREDOS.read_text(encoding='utf-8'))


def salvar_segredos(s):
    """dict -> segredos.json (usado quando um token é trocado/renovado)"""
    SEGREDOS.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding='utf-8')


# **params = argumentos nomeados variáveis, viram um dict: get(url, fields='id', limit=50) -> params = {'fields': 'id', 'limit': 50}
def get(url, **params):
    """GET que levanta erro com a mensagem da Meta (em vez de um 400 genérico)"""
    r = requests.get(url, params=params, timeout=30)   # monta a query string sozinho (?fields=id&limit=50)
    dados = r.json()
    if 'error' in dados:
        raise RuntimeError(dados['error'].get('message', dados['error']))
    return dados


def paginar(url, **params):
    """Percorre todas as páginas de uma lista da Graph API"""
    dados = get(url, **params)
    while True:
        # yield = "yield return" do C#: a função vira um iterador (IEnumerable) e entrega item por item
        yield from dados.get('data', [])
        prox = dados.get('paging', {}).get('next')
        if not prox:
            return
        dados = requests.get(prox, timeout=30).json()


def insights(url, metricas, token):
    """Pede todas as métricas juntas; se a Meta recusar alguma, pede uma a uma e pula as que falharem"""
    def valor(m):   # a Meta devolve o número em formatos diferentes conforme a métrica; esta função normaliza
        vals = m.get('values')
        if isinstance(vals, list) and vals:
            v = vals[0]
            return v.get('value') if isinstance(v, dict) else v
        tv = m.get('total_value')
        return tv.get('value') if isinstance(tv, dict) else tv

    def ler(resp):
        dados = resp.get('data', []) if isinstance(resp, dict) else resp
        return {m['name']: valor(m) for m in dados if isinstance(m, dict) and 'name' in m}
    try:
        return ler(get(url, metric=','.join(metricas), access_token=token))
    except RuntimeError:
        out = {}
        for m in metricas:
            try:
                out.update(ler(get(url, metric=m, access_token=token)))
            except RuntimeError as e:
                ERROS_INSIGHTS.add(str(e)[:160])
        return out


# (definida depois da função que a usa: tudo bem em Python, o nome só é procurado quando a função RODA)
ERROS_INSIGHTS = set()   # motivos das métricas recusadas (mostrados no fim de cada rede)


def achatar(d):
    """{'reacoes': {'like': 3, 'love': 1}} -> {'reacoes_like': 3, 'reacoes_love': 1} (CSV só aceita valor simples)"""
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            for k2, v2 in v.items():
                out[f'{k}_{k2}'] = v2
        else:
            out[k] = v
    return out


# ---------- Instagram ----------
# Nomes das métricas pedidas a cada Reel (a Meta muda esses nomes de tempos em tempos)
IG_METRICAS = ['views', 'reach', 'likes', 'comments', 'shares', 'saved', 'total_interactions',
               'ig_reels_avg_watch_time', 'ig_reels_video_view_total_time']


def conta_instagram(s):
    """Descobre (base da API, id da conta, token) conforme o tipo de token.
    IGAA... = login do Instagram -> graph.instagram.com, renovado a cada execução.
    EAA...  = login unificado -> graph.facebook.com; a conta vem do debug_token."""
    token = s['instagram_token'].strip()
    if not token.startswith('EAA'):                    # StartsWith
        try:   # renova (vale 60 dias; renovando sempre, nunca vence)
            token = get(f'{IG}/refresh_access_token', grant_type='ig_refresh_token', access_token=token)['access_token']
            s['instagram_token'] = token
            salvar_segredos(s)
        except RuntimeError:
            pass   # token com menos de 24 h não renova
        return IG, 'me', token                          # devolve 3 valores (tupla); quem chama faz `base, conta, token = ...`

    if s.get('instagram_id'):   # id fixo (aparece no painel do app, embaixo do nome da conta)
        return FB, str(s['instagram_id']).strip(), token

    # pergunta à Meta de quem é o token (debug_token usa o "token do app" = id|chave secreta)
    info = get(f'{FB}/debug_token', input_token=token,
               access_token=f"{s['meta_app_id']}|{s['meta_app_secret']}")['data']
    if not info.get('is_valid'):
        raise RuntimeError(f"token inválido ou vencido ({info.get('error', {}).get('message', '')}). Gere outro no painel")
    venc = info.get('expires_at')   # 0 = não vence
    if venc:
        print(f"  token vale até {dt.datetime.fromtimestamp(venc):%d/%m/%Y %H:%M}")
    for g in info.get('granular_scopes', []):
        if g.get('scope', '').startswith('instagram') and g.get('target_ids'):
            return FB, g['target_ids'][0], token
    print(f"  tipo: {info.get('type')} | permissões: {', '.join(info.get('scopes', []))}")
    for g in info.get('granular_scopes', []):
        print(f"    {g.get('scope')}: contas {g.get('target_ids', 'nenhuma atribuída')}")
    if 'instagram_manage_insights' not in info.get('scopes', []):
        print('  falta a permissão instagram_manage_insights na configuração (Etapa 1)')
    raise RuntimeError('não achei a conta do Instagram nesse token. Gere o token entrando com a @omiolo3d')


def instagram():
    """[{id, titulo, publicado, link, views, reach, ..., tempo_medio_s}] dos Reels da conta"""
    base, conta, token = conta_instagram(ler_segredos())
    linhas = []
    campos = 'id,caption,media_product_type,timestamp,permalink'
    for m in paginar(f'{base}/{conta}/media', fields=campos, access_token=token, limit=50):   # cada post da conta
        if m.get('media_product_type') != 'REELS':     # ignora fotos/carrosséis
            continue
        n = insights(f'{base}/{m["id"]}/insights', IG_METRICAS, token)
        if n.get('ig_reels_avg_watch_time') is not None:
            n['tempo_medio_s'] = round(n['ig_reels_avg_watch_time'] / 1000, 1)   # vem em milissegundos
        linhas.append({'id': m['id'], 'titulo': (m.get('caption') or '').split('\n')[0][:120],
                       'publicado': m['timestamp'][:10], 'link': m.get('permalink', ''), **n})
    if linhas and not any(len(l) > 4 for l in linhas):
        print('  métricas vazias. Motivo da Meta:', ' | '.join(ERROS_INSIGHTS) or '?')
        print('  -> provavelmente falta instagram_manage_insights no token (Etapa 1 do app, gere o token de novo)')
    return linhas


# ---------- Facebook ----------
FB_METRICAS = ['blue_reels_play_count', 'fb_reels_total_plays', 'fb_reels_replay_count',
               'post_impressions_unique', 'post_video_avg_time_watched', 'post_video_view_time',
               'post_video_likes_by_reaction_type', 'post_video_social_actions']


def token_da_pagina(s):
    """Troca o token do Explorador por um token de Página que não vence e guarda no segredos.json.
    Se houver um facebook_user_token novo no segredos.json, ele SEMPRE gera um token de Página novo
    (é assim que se conserta o erro de sessão invalidada: cole um token novo do Explorador e rode de novo)."""
    if s.get('facebook_page_token') and not s.get('facebook_user_token'):
        return s['facebook_page_id'], s['facebook_page_token']
    if not s.get('facebook_user_token'):
        raise RuntimeError('falta "facebook_user_token" no segredos.json (veja o passo do Explorador da Graph API)')
    longo = get(f'{FB}/oauth/access_token', grant_type='fb_exchange_token', client_id=s['meta_app_id'],
                client_secret=s['meta_app_secret'], fb_exchange_token=s['facebook_user_token'])['access_token']
    paginas = get(f'{FB}/me/accounts', access_token=longo)['data']
    if not paginas and s.get('facebook_page_id'):
        # Página de um portfólio empresarial (Business) às vezes não aparece em /me/accounts:
        # pede o token direto pelo id da Página que já conhecemos
        try:
            p = get(f"{FB}/{s['facebook_page_id']}", fields='id,name,access_token', access_token=longo)
            if p.get('access_token'):
                paginas = [p]
        except RuntimeError as e:
            print(f'  (busca direta da Página falhou: {e})')
    if not paginas:
        raise RuntimeError('nenhuma Página encontrada para esse token. No Explorador: adicione a permissão '
                           'business_management, clique em "Generate Access Token" e, na janela do Facebook, '
                           'em "Editar acesso"/"Escolher Páginas" marque a Página O Miolo; copie o token novo')
    p = paginas[0]
    if len(paginas) > 1:
        print('  Páginas:', ', '.join(x['name'] for x in paginas), '-> usando', p['name'])
    s.update(facebook_page_id=p['id'], facebook_page_token=p['access_token'], facebook_pagina=p['name'])   # update = adiciona/sobrescreve várias chaves
    s.pop('facebook_user_token', None)                 # Remove a chave (sem erro se não existir)
    salvar_segredos(s)
    return p['id'], p['access_token']


def facebook():
    """[{id, titulo, publicado, ...métricas}] dos Reels da Página"""
    pid, token = token_da_pagina(ler_segredos())
    try:
        get(f'{FB}/{pid}', fields='id', access_token=token)   # testa o token antes de ler os vídeos
    except RuntimeError as e:
        if 'session' in str(e).lower() or 'validating access token' in str(e).lower():
            raise RuntimeError('token do Facebook invalidado (logout ou troca de senha derruba o token, e logar de novo '
                               'NÃO o revive). Gere um token novo no Explorador da Graph API, cole em "facebook_user_token" '
                               'no pc/segredos.json e rode de novo: o script troca pelo token de Página sozinho.') from e
        raise
    linhas = []
    for v in paginar(f'{FB}/{pid}/video_reels', fields='id,description,created_time', access_token=token, limit=50):
        n = achatar(insights(f'{FB}/{v["id"]}/video_insights', FB_METRICAS, token))
        if n.get('post_video_avg_time_watched') is not None:
            n['tempo_medio_s'] = round(n['post_video_avg_time_watched'] / 1000, 1)   # milissegundos
        linhas.append({'id': v['id'], 'titulo': (v.get('description') or '').split('\n')[0][:120],
                       'publicado': v['created_time'][:10], **n})
    return linhas
