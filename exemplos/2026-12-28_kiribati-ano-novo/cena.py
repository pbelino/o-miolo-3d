"""Ano-Novo em Kiribati / linha internacional de data — por que um país entra no ano antes de todos. Uso: python3 cena.py [preview|final]"""
# ---------------------------------------------------------------------------------------------
# ESTRUTURA DE TODO cena.py (o roteiro vira animação 3D)
#   1. Cabeçalho: acha lib/, importa a biblioteca (hype3d) e lê roteiro.json.
#   2. T = {nº da cena: (início, fim)} em segundos -> toda animação é marcada relativa à cena (ex.: T[3][0] + 0.6).
#   3. nova_cena(...) + cenário + peças (posições x, y, z; y positivo = para o fundo, z = altura).
#   4. camera([...]): lista de "chaves" (tempo, posição, alvo, lente). Entre chaves a câmera desliza.
#   5. Uma seção por cena do roteiro: animações (surgir, mover, piscar...), rótulos, selos e sons.
#   6. Render: "preview" grava 8 quadros soltos em prev/; "final" grava todos os quadros em out/ e
#      salva os eventos (sons, rótulos) no roteiro.json para o monta.py.
# Rodar (na nuvem): python3 cena.py preview   |   python3 cena.py final
# Funções usadas aqui estão em lib/hype3d.py (índice com imagens em assets/catalogo.md).
# ---------------------------------------------------------------------------------------------
import sys, os, json, math, random
aqui = os.path.dirname(os.path.abspath(__file__))   # pasta deste vídeo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(aqui)), 'lib'))   # sobe 2 pastas (videos/ -> raiz) e aponta para lib/
import bpy
from hype3d import *          # traz todas as funções públicas da biblioteca 3D (como um `using static`)

modo = sys.argv[1] if len(sys.argv) > 1 else 'preview'   # argumento da linha de comando (padrão: preview)
rp = os.path.join(aqui, 'roteiro.json')
r = json.load(open(rp, encoding='utf-8'))
T = {c['id']: (c['inicio'], c['inicio'] + c['dur']) for c in r['cenas']}   # {1: (0.0, 7.5), 2: (7.5, 13.5), ...}
FIM = r['total']

s = nova_cena(*((360, 640) if modo == 'preview' else (720, 1280)))   # *(...) espalha a tupla como 2 argumentos; prévia em resolução menor
s.frame_start, s.frame_end = 1, f(FIM)   # duração do vídeo em quadros

cenario_espaco(com_lua=False)   # a história é do planeta inteiro: o globo visto do espaço, com a linha da data no Pacífico

R = 4.5                                                               # raio do globo
terra = globo((0.0, 0.0, 0.0), r=R, nome='terra')

def ponto(lat, lon, alt=1.02):
    """posição na superfície do globo (lat/lon em graus; lon -90 = de frente para a câmera; maior = mais a leste/direita)"""
    a, b = math.radians(lon), math.radians(lat)
    return (R * alt * math.cos(b) * math.cos(a), R * alt * math.cos(b) * math.sin(a), R * alt * math.sin(b))

def linha(desvio, nome, cor='destaque'):
    """linha da data: contas de polo a polo; desvio(lat) empurra a linha para o leste (graus)"""
    g = vazio((0, 0, 0), nome); g.parent = terra
    for k in range(140):
        lat = -84 + k * 168 / 139
        caixa((0.16, 0.16, 0.16), ponto(lat, -90 + desvio(lat)), cor, pai=g, chanfro=0.0)
    return g

reta = linha(lambda lat: 0, 'linha_antiga', 'cinza_claro')                     # a linha antes de 1995
curva = linha(lambda lat: 26 * math.exp(-((lat + 3) / 10) ** 2), 'linha_nova')   # depois: contorna Kiribati
curva.scale = (0, 0, 0)
kiri = esfera(0.26, ponto(-3, -80, 1.04), 'destaque', nome='kiribati', sub=1); kiri.parent = terra   # ilhas do leste de Kiribati
eua = esfera(0.22, ponto(22, -80, 1.04), 'creme', nome='ilhas_eua', sub=1); eua.parent = terra       # ilhas desabitadas dos EUA

camera([
    (0.0, (0.0, -10.5, 0.3), (0.0, 0.0, 0.3), 38),                    # cena 1: o globo enche o quadro no quadro 0
    (T[1][1] - 0.3, (0.0, -10.2, 0.3), (0.0, 0.0, 0.3), 38),
    (T[2][0] + 0.4, (0.0, -10.2, 0.6), (0.0, 0.0, 0.6), 38),           # cena 2: mais perto da linha
    (T[2][1] - 0.3, (0.0, -10.0, 0.6), (0.0, 0.0, 0.6), 38),
    (T[3][0] + 0.6, (0.0, -10.5, 0.3), (0.0, 0.0, 0.3), 38),          # cena 3: o oceano quase vazio
    (T[3][1] - 0.3, (0.0, -10.2, 0.3), (0.0, 0.0, 0.3), 38),
    (T[4][0] + 0.6, (0.0, -10.4, 1.0), (0.0, 0.0, 0.8), 38),           # cena 4: avião cruzando a linha
    (T[4][1] - 0.3, (0.0, -10.2, 1.0), (0.0, 0.0, 0.8), 38),
    (T[5][0] + 0.6, (0.4, -10.2, -0.2), (0.4, 0.0, -0.2), 38),         # cena 5: a linha muda de lugar
    (T[5][1] - 0.3, (0.4, -10.0, -0.2), (0.4, 0.0, -0.2), 38),
    (T[6][0] + 0.6, (0.5, -9.8, -0.3), (0.5, 0.0, -0.3), 40),         # cena 6: Kiribati primeiro
    (T[6][1] - 0.3, (0.5, -9.6, -0.3), (0.5, 0.0, -0.3), 40),
    (T[7][0] + 0.4, (0.0, -10.5, 0.3), (0.0, 0.0, 0.3), 38),          # cena 7: volta ao globo (loop)
    (FIM, (0.0, -10.2, 0.3), (0.0, 0.0, 0.3), 38),
])

# --- cena 1: o globo com a linha da data e as duas ilhas ---
pl_k = placa('Kiribati', (0.7, -5.0, -1.2), tam=0.18)                 # já no quadro 0, sem surgir
pl_e = placa('Ilhas dos EUA', (0.75, -4.6, 2.35), tam=0.15)
rotulo(0.0, 2.6, r['gancho_rotulo'])
rotulo(2.7, T[1][1], '26 horas depois')
sumir(pl_k, T[1][1] - 0.15); sumir(pl_e, T[1][1] - 0.15)

# --- cena 2 (virada): a linha pula um dia inteiro ---
for o in reta.children:
    cores(o, [(T[2][0] + 0.3, 'destaque'), (T[5][0] + 0.8, 'cinza_claro')])
som(T[2][0] + 0.3, 'ding')
pl_a = placa('Amanhã', (-0.7, -5.0, 0.9), tam=0.18); surgir(pl_a, T[2][0] + 0.8, som_tipo=None)
pl_h = placa('Hoje', (0.6, -5.0, 0.9), tam=0.18); surgir(pl_h, T[2][0] + 1.1, som_tipo=None)
rotulo(T[2][0] + 0.3, T[2][1], 'Pula um dia')
sumir(pl_a, T[2][1] - 0.15); sumir(pl_h, T[2][1] - 0.15)

# --- cena 3: o dia precisa trocar em algum lugar; ali quase não tem gente ---
foco((0.0, -4.8, 2.6), T[3][0] + 1.2, T[3][1] - 0.3)
rotulo(T[3][0] + 0.3, T[3][0] + 2.8, 'Em algum lugar')
rotulo(T[3][0] + 2.9, T[3][1], 'Oceano vazio')

# --- cena 4: cruzar a linha para o oeste pula para o dia seguinte ---
av, _ = aviao((1.0, -5.0, 1.4), esc=0.06)
av.rotation_euler = (0, 0, math.radians(180))                         # nariz para o oeste (esquerda)
surgir(av, T[4][0] + 0.2, final=(0.06, 0.06, 0.06), som_tipo='whoosh')
mover(av, T[4][0] + 0.4, T[4][1] - 0.4, (-0.9, -5.0, 1.4))
pl_1 = placa('+1 dia', (-0.6, -5.0, 2.0), tam=0.18); surgir(pl_1, T[4][0] + 2.4, som_tipo='ding')
rotulo(T[4][0] + 0.3, T[4][1], 'Para o oeste: +1 dia')
sumir(av, T[4][1] - 0.15); sumir(pl_1, T[4][1] - 0.15)

# --- cena 5: Kiribati tinha ilhas dos dois lados; em 1995, empurrou a linha ---
piscar(kiri, T[5][0] + 0.3, n=2, cor='alerta')
sumir(reta, T[5][0] + 2.6, 0.4)
surgir(curva, T[5][0] + 2.8, 0.6, final=(1, 1, 1), som_tipo='whoosh')
pl_95 = placa('1995', (0.6, -5.0, 1.4), tam=0.2); surgir(pl_95, T[5][0] + 3.0, som_tipo=None)
rotulo(T[5][0] + 0.3, T[5][0] + 2.7, 'Dois dias no país')
rotulo(T[5][0] + 2.8, T[5][1], 'Empurrou a linha')
sumir(pl_95, T[5][1] - 0.15)

# --- cena 6: as ilhas do leste viraram o primeiro lugar habitado no Ano-Novo ---
cores(kiri, [(T[6][0] + 0.3, 'creme'), (T[6][0] + 0.6, 'destaque')])
foco(ponto(-3, -80, 1.2), T[6][0] + 0.4, T[6][1] - 0.2)
pl_1o = placa('1º no Ano-Novo', (0.4, -5.0, -1.5), tam=0.15); surgir(pl_1o, T[6][0] + 0.8, som_tipo='ding')
rotulo(T[6][0] + 0.3, T[6][1], 'Primeiro habitado')
sumir(pl_1o, T[6][1] - 0.15)

# --- cena 7: volta ao globo (emenda com o começo); CTA só na tela ---
rotulo(T[7][0] + 0.4, FIM, r.get('cta_texto', 'COMENTA AÍ'))

PREV = [0.0, T[1][1] - 0.6, T[2][1] - 0.6, T[3][1] - 0.6, T[4][1] - 0.6, T[5][1] - 0.4, T[6][1] - 0.5, FIM - 0.5]
# ---------- render ----------
if modo == 'preview':                     # prévia: só os instantes da lista PREV
    for t in PREV:
        s.frame_set(f(t)); s.render.filepath = os.path.join(aqui, 'prev', f'p_{t:05.1f}.png')
        bpy.ops.render.render(write_still=True)
else:
    s.render.filepath = os.path.join(aqui, 'out', 'q_')   # final: out/q_0001.png, q_0002.png... (o ffmpeg junta depois)
    bpy.ops.render.render(animation=True)
    salvar_eventos(rp)                    # grava sons/rótulos/selos no roteiro.json
print('FEITO', modo)
