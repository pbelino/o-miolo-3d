"""Calor recorde no Natal / casa que não esfria — a laje guarda o calor e a cor do telhado muda tudo. Uso: python3 cena.py [preview|final]"""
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

cenario_campo()   # a história acontece numa casa de bairro: casa em corte no terreno, sol e céu por cima

for k in range(5):                                                    # nuvens no alto: o topo do quadro nunca fica liso
    nuvem((-7 + k * 3.6, 9.0 + (k % 2) * 2, 8.5 + (k % 3) * 0.8), 1.6, 'cinza', nome=f'nv{k}')
for i in range(-8, 6):                                               # quintal e calçada em placas até a borda de baixo
    for j in range(-7, 0):
        caixa((1.94, 1.94, 0.06), (i * 2 + 1, j * 2 + 1, 0.0), ('cinza', 'cinza_claro')[(i + j) % 2], chanfro=0.0)
for i in range(4, 17):                                                # 2ª calçada (cena 5), acima das ondulações do campo
    for j in range(-7, 3):
        caixa((1.94, 1.94, 0.5), (i * 2 + 1, j * 2 + 1, 0.05), ('cinza', 'cinza_claro')[(i + j) % 2], chanfro=0.0)
for k in range(6):                                                    # vizinhança: casinhas no fundo
    casa((-9 + k * 3.6, 8.0, 0.0), esc=2.2, nome=f'viz{k}')

camera([
    (0.0, (4.2, -10.5, 7.8), (0.0, 0.5, 2.6), 26),                    # cena 1: casa em corte grande no quadro 0
    (T[1][1] - 0.3, (3.9, -9.9, 7.5), (0.0, 0.5, 2.6), 26),
    (T[2][0] + 0.4, (5.8, -9.0, 5.0), (0.0, 0.5, 2.8), 26),           # cena 2: noite, termômetros lado a lado
    (T[2][1] - 0.3, (5.4, -8.6, 5.0), (0.0, 0.5, 2.8), 26),
    (T[3][0] + 0.6, (1.5, -8.6, 8.4), (0.0, 0.5, 3.4), 26),           # cena 3: sol entrando na laje
    (T[3][1] - 0.3, (1.3, -8.2, 8.2), (0.0, 0.5, 3.4), 26),
    (T[4][0] + 0.6, (2.0, -8.4, 5.4), (0.0, 0.5, 2.2), 26),           # cena 4: laje devolvendo calor para dentro
    (T[4][1] - 0.3, (1.8, -8.0, 5.3), (0.0, 0.5, 2.2), 26),
    (T[5][0] - 1 / FPS, (1.8, -8.0, 5.3), (0.0, 0.5, 2.2), 26),
    (T[5][0], (20.0, -10.5, 7.6), (20.0, 0.5, 2.0), 26),              # cena 5: corte seco para dois telhados lado a lado
    (T[5][1] - 0.3, (20.0, -10.0, 7.4), (20.0, 0.5, 2.0), 26),
    (T[6][0] + 0.6, (21.2, -9.6, 7.4), (21.2, 0.5, 2.2), 26),         # cena 6: telhado claro devolvendo o sol
    (T[6][1] - 0.3, (21.2, -9.2, 7.2), (21.2, 0.5, 2.2), 26),
    (T[7][0] - 1 / FPS, (21.2, -9.2, 7.2), (21.2, 0.5, 2.2), 26),
    (T[7][0], (4.2, -10.5, 7.8), (0.0, 0.5, 2.6), 26),                # cena 7: corte seco de volta à casa (loop)
    (FIM, (3.9, -9.9, 7.5), (0.0, 0.5, 2.6), 26),
])

# --- cena 1: casa em corte (sem a parede da frente): laje grossa em cima, quarto embaixo ---
casa_c = vazio((0.0, 0.5, 0.0), 'casa_corte')
caixa((5.4, 4.2, 0.2), (0, 0, 0.1), 'cinza_claro', pai=casa_c, chanfro=0.02)              # piso
caixa((5.4, 0.25, 3.0), (0, 2.0, 1.6), 'creme', pai=casa_c, chanfro=0.03)                 # parede do fundo
for sx in (-1, 1):
    caixa((0.25, 4.2, 3.0), (sx * 2.6, 0, 1.6), 'creme', pai=casa_c, chanfro=0.03)        # paredes laterais
laje = caixa((5.8, 4.6, 0.55), (0.0, 0.5, 3.35), 'destaque_escuro', nome='laje', chanfro=0.04)   # a laje (o "miolo" da história), já quente no quadro 0
cores(laje, [(T[3][0] + 2.0, 'destaque'), (T[4][1] - 0.8, 'destaque_escuro')])   # esquenta de dia (cena 3) e esfria devagar (cena 4)
cama = caixa((2.2, 1.4, 0.45), (-1.1, 1.2, 0.45), 'frio', nome='cama', chanfro=0.08)
caixa((0.5, 1.3, 0.2), (-2.0, 1.2, 0.78), 'creme', chanfro=0.06)                          # travesseiro
mor = pessoa((1.0, 0.6, 0.2), 'cinza_claro', nome='morador', esc=0.95)
t_in, b_in = termometro((1.9, 1.6, 0.2), esc=0.9, nome='termo_dentro')
t_out, b_out = termometro((3.5, -1.4, 0.0), esc=1.1, nome='termo_fora')
astro = sol((-3.4, 3.0, 7.4), r=0.8)
pl_r = placa('36,6 °C', (4.0, -2.2, 3.3), tam=0.34)                   # já no quadro 0, sem surgir
rotulo(0.0, 2.6, r['gancho_rotulo'])
rotulo(2.7, T[1][1], 'Não esfria')
sumir(pl_r, T[1][1] - 0.15)

# --- cena 2 (virada): à noite, a rua esfria antes da laje ---
mover(astro, T[2][0] + 0.1, T[2][0] + 0.9, (-6.0, 3.0, -2.0))         # o sol se põe
lua_r, lua_c = lua((3.6, 6.0, 7.6), r=0.7); surgir(lua_r, T[2][0] + 0.8, som_tipo='ding')
mover(b_out, T[2][0] + 1.0, T[2][0] + 2.0, (1.0, 1.0, 0.35), prop='scale')   # termômetro de fora cai
pl_f = placa('Rua', (3.4, -1.6, 3.0), tam=0.28); surgir(pl_f, T[2][0] + 1.0, som_tipo=None)
pl_l = placa('Laje', (0.0, -1.9, 4.1), tam=0.28); surgir(pl_l, T[2][0] + 1.6, som_tipo=None)
rotulo(T[2][0] + 0.3, T[2][1], 'A laje não esfria')

# --- cena 3: de dia, a laje guarda o calor do sol (panela de ferro) ---
sumir(lua_r, T[3][0] + 0.1)
mover(astro, T[3][0] + 0.1, T[3][0] + 0.7, (-1.6, 2.0, 8.4))          # volta o sol do meio-dia
mover(b_out, T[3][0] + 0.2, T[3][0] + 0.8, (1.0, 1.0, 1.0), prop='scale')
raios = []
for k in range(4):                                                    # raios do sol descendo até a laje
    s_ = seta((-2.0 + k * 1.3, 0.5, 6.2), comp=1.4, cor='destaque'); s_.rotation_euler = (0, math.radians(90), 0)   # aponta para baixo (-z)
    surgir(s_, T[3][0] + 0.8 + k * 0.25, som_tipo='pop' if k == 0 else None); raios.append(s_)
pan = vazio((-3.6, -2.0, 0.0), 'panela')                              # panela de ferro ao lado, ainda quente
cilindro(0.7, 0.35, (0, 0, 0.25), 'grafite', 14, pai=pan)
caixa((1.0, 0.12, 0.08), (1.1, 0, 0.35), 'grafite', pai=pan, chanfro=0.02)
surgir(pan, T[3][0] + 3.6, som_tipo='thud')
rotulo(T[3][0] + 0.3, T[3][0] + 3.4, 'Guarda o calor')
rotulo(T[3][0] + 3.5, T[3][1], 'Panela de ferro')
for o in raios + [pan, pl_f, pl_l]:
    sumir(o, T[3][1] - 0.15)

# --- cena 4: à noite, ela devolve o calor para dentro até de madrugada ---
mover(astro, T[4][0] + 0.1, T[4][0] + 0.7, (-6.0, 3.0, -2.0))
lua2, _ = lua((3.6, 6.0, 7.6), r=0.7, nome='lua2'); surgir(lua2, T[4][0] + 0.6, som_tipo=None)
mover(b_out, T[4][0] + 0.6, T[4][0] + 1.4, (1.0, 1.0, 0.35), prop='scale')
ondas = []
for k in range(3):                                                    # calor descendo da laje para o quarto
    s_ = seta((-1.4 + k * 1.4, 0.4, 2.4), comp=1.1, cor='destaque'); s_.rotation_euler = (0, math.radians(90), 0)
    surgir(s_, T[4][0] + 1.0 + k * 0.3, som_tipo='pop' if k == 0 else None); ondas.append(s_)
mover(b_in, T[4][0] + 1.6, T[4][0] + 3.0, (1.0, 1.0, 1.0), prop='scale', som_tipo='sobe')
rotulo(T[4][0] + 0.3, T[4][1], 'Até de madrugada')
for o in ondas:
    sumir(o, T[4][1] - 0.15)

# --- cena 5: dois telhados, escuro e claro, sob o mesmo sol (lá em x = 20) ---
X = 20.0
def casinha(x, cor_teto, nome):
    g = vazio((x, 0.5, 0.3), nome)
    caixa((3.2, 3.0, 2.4), (0, 0, 1.2), 'creme', pai=g, chanfro=0.05)
    teto = caixa((3.6, 3.4, 0.35), (0, 0, 2.6), cor_teto, nome=f'{nome}_teto', pai=g, chanfro=0.04)
    caixa((0.8, 0.05, 1.4), (0, -1.52, 0.7), 'grafite', pai=g, chanfro=0.0)              # porta
    return g, teto
c_esc, teto_esc = casinha(X - 2.4, 'grafite', 'casa_escura')
c_cla, teto_cla = casinha(X + 2.4, 'creme', 'casa_clara')
sol2 = sol((X, 3.0, 8.4), r=0.9, nome='sol2')
te, be = termometro((X - 2.4, -1.8, 0.3), esc=0.9, nome='termo_escuro')
tc, bc = termometro((X + 2.4, -1.8, 0.3), esc=0.9, nome='termo_claro')
be.scale.z = 0.5; bc.scale.z = 0.5
mover(be, T[5][0] + 1.4, T[5][0] + 3.0, (1.0, 1.0, 1.0), prop='scale', som_tipo='sobe')
cores(teto_esc, [(T[5][0] + 1.4, 'destaque_escuro')])
rotulo(T[5][0] + 0.3, T[5][0] + 2.8, 'Cor do telhado')
rotulo(T[5][0] + 2.9, T[5][1], 'Escuro esquenta')

# --- cena 6: o telhado claro devolve boa parte do sol para o céu ---
for k in range(3):
    d = seta((X + 1.6 + k * 0.8, 0.5, 5.0), comp=1.2, cor='destaque'); d.rotation_euler = (0, math.radians(90), 0)   # sol chegando
    surgir(d, T[6][0] + 0.3 + k * 0.2, som_tipo='pop' if k == 0 else None); sumir(d, T[6][0] + 1.4, 0.2)
    u = seta((X + 1.6 + k * 0.8, 0.5, 4.2), comp=1.2, cor='creme'); u.rotation_euler = (0, math.radians(-90), 0)    # sol voltando para o céu
    surgir(u, T[6][0] + 1.5 + k * 0.2, som_tipo='whoosh' if k == 0 else None)
    mover(u, T[6][0] + 1.6, T[6][1] - 0.3, (X + 1.6 + k * 0.8, 0.5, 7.6))
foco((X + 2.4, 0.5, 3.4), T[6][0] + 1.5, T[6][1] - 0.2)
rotulo(T[6][0] + 0.3, T[6][1], 'Claro devolve o sol')

# --- cena 7: volta à casa em corte (emenda com o começo); CTA só na tela ---
mover(astro, T[7][0] - 0.05, T[7][0], (-3.4, 3.0, 7.4))
sumir(lua2, T[7][0] - 0.05, 0.05)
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
