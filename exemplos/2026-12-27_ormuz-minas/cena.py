"""Estreito de Ormuz / mina naval — como uma mina de fundo sente o navio sem encostar. Uso: python3 cena.py [preview|final]"""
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

cenario_mar(nivel=0.0)   # a história acontece no mar: corte debaixo d'água (mina no fundo, petroleiro em cima)

def pintar(g, chaves):
    """aplica cores() em todas as partes de um grupo (peças com vários pedaços)"""
    for c in g.children_recursive:
        if c.type == 'MESH':
            cores(c, chaves)

# --- fundo do mar: placas e pedras até a borda de baixo (sem faixa lisa) ---
Z = -8.0                                                              # profundidade do fundo
rnd = random.Random(5)
for i in range(-10, 11):
    for j in range(-6, 12):
        caixa((1.94, 1.94, 0.2), (i * 2, j * 2, Z - 0.1), ('cinza', 'grafite')[(i + j) % 2], chanfro=0.0)
for i in range(-12, 13):                                              # superfície vista de baixo: placas claras/escuras (topo com detalhe)
    for j in range(-6, 14):
        caixa((1.94, 1.94, 0.12), (i * 2, j * 2, -0.05), ('frio', 'cinza')[(i + j) % 2], chanfro=0.0)
for k in range(40):                                                   # partículas flutuando na água
    esfera(rnd.uniform(0.05, 0.12), (rnd.uniform(-9, 9), rnd.uniform(-3, 8), rnd.uniform(-6.5, -1.5)), 'cinza_claro', sub=1)
for k in range(30):
    pedra((rnd.uniform(-16, 16), rnd.uniform(-4, 22), Z), rnd.uniform(0.4, 1.0))
# o estreito visto de cima (cenas 5 e 6) fica longe, em x = 200, com terra dos dois lados
X2 = 200.0
for s_ in (-1, 1):
    caixa((90, 60, 3), (X2, s_ * 41, 0.5), 'verde2', chanfro=0.6)
    for k in range(8):
        pedra((X2 - 30 + k * 8, s_ * 12, 1.0), rnd.uniform(1.2, 2.2))
    for k in range(70):                                               # morros e arbustos: a terra não fica lisa
        esfera(rnd.uniform(0.8, 2.2), (X2 + rnd.uniform(-40, 40), s_ * rnd.uniform(13, 60), 2.0), rnd.choice(['verde', 'cinza', 'grafite']), sub=1).scale = (1.4, 1.0, 0.5)
for k in range(260):                                                   # espuma das ondas: o mar nunca fica liso
    caixa((rnd.uniform(0.8, 1.8), 0.18, 0.08), (X2 + rnd.uniform(-30, 30), rnd.uniform(-11, 11), 0.08), 'cinza_claro', chanfro=0.0)

camera([
    (0.0, (0.0, -10.5, -4.6), (0.0, 0.0, -3.4), 24),                  # cena 1: mina no fundo e casco em cima
    (T[1][1] - 0.3, (0.0, -9.8, -4.6), (0.0, 0.0, -3.4), 24),
    (T[2][0] + 0.4, (2.5, -9.5, -5.2), (0.0, 0.0, -4.2), 24),         # cena 2: corte, perto da mina
    (T[2][1] - 0.3, (2.0, -9.0, -5.2), (0.0, 0.0, -4.2), 24),
    (T[3][0] + 0.6, (-1.5, -11.0, -3.0), (0.0, 0.0, -2.0), 22),       # cena 3: olha o casco de aço
    (T[3][1] - 0.3, (-1.0, -10.5, -3.0), (0.0, 0.0, -2.0), 22),
    (T[4][0] + 0.6, (0.0, -10.5, -4.6), (0.0, 0.0, -3.4), 24),        # cena 4: linhas do ímã e ondas do motor
    (T[4][1] - 0.3, (0.0, -9.8, -4.6), (0.0, 0.0, -3.4), 24),
    (T[5][0] - 1 / FPS, (0.0, -9.8, -4.6), (0.0, 0.0, -3.4), 24),
    (T[5][0], (X2, -18.0, 38.0), (X2, 3.0, 0.0), 26),                 # cena 5: corte seco para o estreito visto do alto
    (T[5][1] - 0.3, (X2, -16.0, 35.0), (X2, 3.0, 0.0), 26),
    (T[6][0] + 0.6, (X2, -12.0, 17.0), (X2, 0.5, 1.5), 26),            # cena 6: barril e caminhão de diesel
    (T[6][1] - 0.3, (X2, -11.4, 16.2), (X2, 0.5, 1.5), 26),
    (T[7][0] - 1 / FPS, (X2, -11.4, 16.2), (X2, 0.5, 1.5), 26),
    (T[7][0], (0.0, -10.5, -4.6), (0.0, 0.0, -3.4), 24),              # cena 7: corte seco de volta à mina (loop)
    (FIM, (0.0, -9.8, -4.6), (0.0, 0.0, -3.4), 24),
])

# --- cena 1: mina pousada no fundo e o casco do petroleiro chegando por cima ---
mina, sensor = mina_naval((0.0, 0.0, Z), esc=1.8)
pet = petroleiro((-9.0, 0.0, -0.9), esc=0.7)
mover(pet, 0.0, T[2][1], (2.0, 0.0, -0.4))                            # o navio passa devagar sobre a mina
rotulo(0.0, 2.6, r['gancho_rotulo'])
rotulo(2.7, T[1][1], 'O Irã diz: minas')

# --- cena 2 (virada): ela nem encosta; o sensor acende com o navio lá em cima ---
dist = cilindro(0.06, 6.4, (0.0, -0.6, -4.6), 'cinza_claro', 6, nome='distancia')   # régua entre o fundo e o casco
surgir(dist, T[2][0] + 0.1, som_tipo='whoosh')
cores(sensor, [(T[2][0] + 1.2, 'alerta'), (T[2][1] - 0.2, 'destaque')])
som(T[2][0] + 1.2, 'alerta')
rotulo(T[2][0] + 0.3, T[2][1], 'Sem encostar')
sumir(dist, T[2][1] - 0.15)

# --- cena 3: o petroleiro é uma montanha de aço ---
pintar(pet, [(T[3][0] + 0.5, 'cinza_claro'), (T[4][0] + 0.1, 'grafite')])   # o casco "acende" como metal
foco((2.0, -1.6, -1.2), T[3][0] + 0.8, T[3][1] - 0.2)
rotulo(T[3][0] + 0.3, T[3][1], 'Montanha de aço')

# --- cena 4: o aço entorta o ímã da Terra e o motor faz barulho; a mina sente os dois ---
linhas = []
for k in range(5):                                                    # linhas do campo: retas que se curvam para o casco
    x0 = -4.0 + k * 2.0
    for n in range(7):
        z = Z + 1.0 + n * 1.0
        x = x0 + (2.0 - x0) * 0.12 * n                                 # quanto mais perto do casco, mais puxada
        b = esfera(0.15, (x, -0.8, z), 'creme', nome=f'campo{k}_{n}', sub=1)
        surgir(b, T[4][0] + 0.2 + n * 0.08, 0.2, som_tipo=None); linhas.append(b)
ondas = []
for k in range(3):                                                    # ondas de som saindo da hélice (popa do navio)
    o = cilindro(0.6, 0.06, (-5.0, -0.5, -1.6), 'cinza_claro', 16, rot=(math.radians(90), 0, 0), nome=f'onda{k}')
    t0 = T[4][0] + 2.0 + k * 0.6
    surgir(o, t0, 0.2, som_tipo='whoosh' if k == 0 else None)
    mover(o, t0, t0 + 1.2, (4.0, 4.0, 4.0), prop='scale'); sumir(o, t0 + 1.2, 0.2); ondas.append(o)
piscar(sensor, T[4][0] + 3.4, n=3, cor='alerta')
rotulo(T[4][0] + 0.3, T[4][0] + 2.0, 'Ímã da Terra')
rotulo(T[4][0] + 2.1, T[4][1], 'Barulho do motor')
for o in linhas:
    sumir(o, T[4][1] - 0.15, 0.2)

# --- cena 5: o corredor visto do alto, com petroleiros parados em fila ---
fila = []
for k in range(4):
    p = petroleiro((X2 - 18 + k * 12, -2.0 + (k % 2) * 4, 0.0), esc=0.3, nome=f'fila{k}')
    surgir(p, T[5][0] + 0.2 + k * 0.25, som_tipo='pop' if k == 0 else None); fila.append(p)
pl_q = placa('1/5 do petróleo', (X2, -2.0, 7.0), tam=2.2); surgir(pl_q, T[5][0] + 1.4, som_tipo='ding')
rotulo(T[5][0] + 0.3, T[5][1], 'Em tempos normais')

# --- cena 6: barril sobe, e o diesel vai junto ---
barril = vazio((X2 - 3.0, -4.0, 0.6), 'barril')
cilindro(1.1, 2.6, (0, 0, 1.3), 'destaque', 14, pai=barril)
for dz in (0.5, 1.3, 2.1):
    cilindro(1.14, 0.12, (0, 0, dz), 'destaque_escuro', 14, pai=barril)
subir_do_chao(barril, T[6][0] + 0.2)
mover(barril, T[6][0] + 1.2, T[6][0] + 2.4, (1.0, 1.0, 1.6), prop='scale', som_tipo='sobe')
seta_b = seta((X2 - 0.6, -4.0, 4.8), comp=1.6, cor='destaque'); seta_b.rotation_euler = (0, math.radians(-90), 0)
surgir(seta_b, T[6][0] + 1.2, som_tipo=None)
cam, bau = caminhao((X2 + 3.5, -4.0, 0.6), esc=1.2, rot_z=180)
surgir(cam, T[6][0] + 2.6, som_tipo='thud')
pl_d = placa('Diesel', (X2 + 3.5, -4.4, 4.4), tam=0.4); surgir(pl_d, T[6][0] + 2.8, som_tipo=None)
sumir(pl_q, T[6][0] - 0.05, 0.2)
rotulo(T[6][0] + 0.3, T[6][0] + 2.5, 'Barril sobe')
rotulo(T[6][0] + 2.6, T[6][1], 'Diesel vai junto')

# --- cena 7: volta à mina no fundo (emenda com o começo); CTA só na tela ---
mover(pet, T[7][0] - 0.05, T[7][0], (-9.0, 0.0, -0.9))
mover(pet, T[7][0], FIM, (-6.0, 0.0, -0.9))
rotulo(T[7][0] + 0.4, FIM, r.get('cta_texto', 'COMENTA AÍ'))

PREV = [0.0, T[1][1] - 0.6, T[2][1] - 0.6, T[3][1] - 0.6, T[4][0] + 3.0, T[5][1] - 0.4, T[6][1] - 0.5, FIM - 0.5]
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
