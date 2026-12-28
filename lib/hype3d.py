"""Biblioteca de cenas low-poly v2 (Blender bpy, motor Workbench).

Novidades v2: chanfro nas quinas, paleta mais viva, lente 35 mm (menos "mundo infinito"),
registro de EVENTOS (efeitos sonoros e rótulos) que o monta.py usa.
"""
# =============================================================================================
# GUIA RÁPIDO DO BLENDER EM PYTHON (bpy) — para entender este arquivo
# - `bpy` é a API do Blender. Aqui ele roda "sem tela" (pip install bpy), só para renderizar imagens.
# - bpy.context.scene = a cena atual (como o "documento aberto"). bpy.data = todos os dados (objetos,
#   materiais, curvas...). bpy.ops = "operadores": as mesmas ações dos menus (adicionar cubo, renderizar).
# - Objeto: tem location (posição x,y,z), rotation_euler (rotação em RADIANOS), scale (escala).
#   Eixos: x = esquerda/direita, y = profundidade (para o fundo é +y), z = altura (chão em z=0). 1 unidade ≈ 1 metro.
# - Malha (mesh) = a forma 3D; material = a cor. Low-poly = poucas faces, visual "facetado" de propósito.
# - "vazio" (empty) = objeto invisível usado como PAI: os filhos se movem/escalam junto com ele
#   (como um container/grupo). Por isso as peças devolvem a `raiz` e animamos só ela.
# - ANIMAÇÃO por keyframes: você define o valor numa propriedade e "grava" (keyframe_insert) num quadro
#   (frame). O Blender interpola entre os keyframes. 30 quadros = 1 segundo (FPS). f(t) converte s -> quadro.
# - Motor Workbench: render rápido sem luz realista (cores chapadas + contorno + sombra simples). É o único
#   rápido o suficiente na nuvem (~2 s por quadro).
#
# Este arquivo é a "biblioteca de componentes" dos vídeos: cada cena.py faz `from hype3d import *`
# e chama estas funções. O índice com miniaturas está em assets/catalogo.md.
# =============================================================================================
import bpy, math, random, json

FPS = 30        # quadros por segundo do vídeo
_mats = {}      # cache de materiais por cor (evita criar 500 materiais iguais) — como um Dictionary<cor, Material>
# Listas GLOBAIS do módulo (como campos static). As funções vão adicionando itens e, no fim do render,
# salvar_eventos() grava tudo no roteiro.json para o monta.py (sons, rótulos, selos...).
EVENTOS = []   # {"t": s, "tipo": "pop|sobe|whoosh|thud|clunk|alerta|moedas|ding", ...}
ROTULOS = []   # {"t": s, "fim": s, "texto": "QUENTE"}

from paleta import P, LEGADO
# {**a, **b} = junta dois dicionários (se a chave repetir, vale o segundo). Resultado: COR['destaque'] -> (r, g, b)
COR = {**{k: P[v] for k, v in LEGADO.items()}, **P}   # nomes novos (paleta.py) + nomes antigos


def f(t):
    """segundos -> número do quadro (o Blender começa no quadro 1)"""
    return int(round(t * FPS)) + 1


def som(t, tipo):
    """Agenda um efeito sonoro no segundo t (o som de verdade é tocado depois pelo monta.py)."""
    EVENTOS.append({'t': round(t, 2), 'tipo': tipo})


def rotulo(t, fim, texto):
    """texto 2D amarelo com borda preta, desenhado pelo monta.py"""
    ROTULOS.append({'t': round(t, 2), 'fim': round(fim, 2), 'texto': texto.upper()})


def salvar_eventos(caminho_roteiro):
    """Grava sons, rótulos, selos, terminal e contador dentro do roteiro.json (chamado no fim do render)."""
    r = json.load(open(caminho_roteiro, encoding='utf-8'))
    r['efeitos'] = sorted(EVENTOS, key=lambda e: e['t'])        # sorted(..., key=...) = OrderBy(e => e.t)
    r['rotulos'] = ROTULOS
    r['chips'], r['terminal'], r['contador'] = CHIPS, TERMINAL, CONTADOR
    json.dump(r, open(caminho_roteiro, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)   # ensure_ascii=False mantém acentos


def nova_cena(largura=720, altura=1280):
    """Zera o Blender e configura o "estilo O Miolo": Workbench, contorno preto, sombra suave, fundo ardósia.
    720x1280 no render final (o monta.py amplia para 1080x1920); 360x640 na prévia."""
    bpy.ops.wm.read_factory_settings(use_empty=True)            # = "Arquivo > Novo" com cena vazia
    _mats.clear()
    s = bpy.context.scene
    s.render.engine = 'BLENDER_WORKBENCH'
    s.render.resolution_x, s.render.resolution_y = largura, altura
    s.render.fps = FPS
    s.view_settings.view_transform = 'Standard'                 # cores fiéis ao hex (o padrão "Filmic" lava as cores)
    sh = s.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'MATERIAL'
    sh.show_shadows = True
    sh.shadow_intensity = 0.3
    sh.show_cavity = True                                       # escurece cantos/quinas: dá volume ao low-poly
    sh.cavity_type = 'WORLD'
    sh.show_object_outline = True
    sh.object_outline_color = (0.0, 0.0, 0.0)
    s.display.shadow_focus = 0.3
    s.display.render_aa = '8'                                   # antisserrilhado (bordas lisas)
    w = bpy.data.worlds.new('ceu'); w.color = COR['fundo']; s.world = w
    s.render.image_settings.file_format = 'PNG'
    return s


def mat(cor):
    """Material de cor sólida, reaproveitado do cache se já existir."""
    k = tuple(round(c, 3) for c in cor)
    if k not in _mats:
        m = bpy.data.materials.new(str(k)); m.diffuse_color = (*cor, 1); _mats[k] = m   # (*cor, 1) = (r, g, b, 1): "espalha" a tupla e põe alfa
    return _mats[k]


def _fin(o, cor, nome=None, pai=None, chanfro=0.0):
    """"Finaliza" um objeto recém-criado: aplica cor, quinas arredondadas (chanfro), nome e pai."""
    if isinstance(cor, str):                                    # isinstance = `cor is string`; aceita nome da paleta ou tupla
        cor = COR[cor]
    o.data.materials.clear(); o.data.materials.append(mat(cor))
    if chanfro:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        b = o.modifiers.new('chanfro', 'BEVEL'); b.width = chanfro; b.segments = 3; b.limit_method = 'ANGLE'   # modificador Bevel = arredonda as quinas
    if nome:
        o.name = nome
    if pai:
        o.parent = pai
    return o


# ---------- formas básicas (todas as peças são feitas combinando estas) ----------
def caixa(tam, loc, cor, nome=None, pai=None, chanfro=0.05):
    # tam = (largura x, profundidade y, altura z); loc = centro (x, y, z)
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.scale = tam
    return _fin(o, cor, nome, pai, min(chanfro, min(tam) * 0.3))


def cilindro(r, h, loc, cor, lados=10, rot=(0, 0, 0), nome=None, pai=None, chanfro=0.03):
    # r = raio, h = altura, lados = nº de faces (poucos lados = visual low-poly); rot em radianos
    bpy.ops.mesh.primitive_cylinder_add(vertices=lados, radius=r, depth=h, location=loc, rotation=rot)
    return _fin(bpy.context.object, cor, nome, pai, min(chanfro, h * 0.3))


def cone(r1, r2, h, loc, cor, lados=10, rot=(0, 0, 0), nome=None, pai=None):
    # cone/tronco: r1 = raio da base, r2 = raio do topo (0 = ponta); rot em radianos
    bpy.ops.mesh.primitive_cone_add(vertices=lados, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    return _fin(bpy.context.object, cor, nome, pai)


def esfera(r, loc, cor, nome=None, pai=None, sub=2):
    # ico-esfera: sub = subdivisões (1 = bem facetada, 2 = mais redonda)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    return _fin(bpy.context.object, cor, nome, pai)


def vazio(loc, nome):
    # objeto invisível (empty) que serve de pai/grupo ou de alvo para a câmera olhar
    o = bpy.data.objects.new(nome, None); o.location = loc
    bpy.context.collection.objects.link(o); return o


# ---------- cenário ----------
# (chao, arvore, pedra e entorno são da v1, com chão infinito; hoje só os cenários abertos usam algo parecido)
def chao(tam=120):
    bpy.ops.mesh.primitive_plane_add(size=tam)
    return _fin(bpy.context.object, 'grama', 'chao')


def arvore(loc, esc=1.0, tipo=None):
    x, y = loc
    tipo = tipo or random.choice(['pinho', 'copa'])
    cilindro(0.14 * esc, 1.0 * esc, (x, y, 0.5 * esc), 'tronco', 6)
    if tipo == 'pinho':
        for i, rr in enumerate((0.85, 0.65, 0.45)):
            bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=rr * esc, depth=0.9 * esc, location=(x, y, (1.1 + i * 0.5) * esc))
            _fin(bpy.context.object, 'folha')
    else:
        esfera(0.85 * esc, (x, y, 1.5 * esc), random.choice(['folha', 'folha2']), sub=1)


def pedra(loc, esc=1.0):
    esfera(0.35 * esc, (loc[0], loc[1], 0.1 * esc), 'cinza_claro', sub=1)


def entorno(raio_livre, raio_max, n=60, seed=1):
    """árvores e pedras perto da ação, para o mundo não parecer infinito"""
    random.seed(seed)
    for _ in range(n):
        a = random.uniform(0, 2 * math.pi); d = random.uniform(raio_livre, raio_max)
        x, y = math.cos(a) * d, math.sin(a) * d + 3
        if y < -4:
            continue  # deixa a frente da câmera limpa
        if random.random() < 0.8:
            arvore((x, y), random.uniform(0.9, 1.5))
        else:
            pedra((x, y), random.uniform(0.7, 1.6))


# ---------- objetos ----------
# Padrão das peças: criam um `vazio` como raiz, penduram as formas nele (pai=raiz) e devolvem a raiz
# (às vezes junto com a parte animável, ex.: (raiz, porta)). Animações são feitas na raiz.
# base redonda para destacar um conceito
def pedestal(loc, cor, r=2.2, nome='pedestal'):
    return cilindro(r, 0.4, (loc[0], loc[1], 0.2), cor, 16, nome=nome, chanfro=0.08)


# personagem genérico: corpo (cilindro), cabeça (esfera), pernas e braços; esc = escala
def pessoa(loc, cor_corpo='cinza_claro', nome='pessoa', esc=1.0):
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    cilindro(0.32, 0.85, (0, 0, 0.8), cor_corpo, 10, pai=raiz)
    esfera(0.27, (0, 0, 1.47), 'pele', pai=raiz)
    for dx in (-0.13, 0.13):
        cilindro(0.11, 0.45, (dx, 0, 0.23), 'grafite', 8, pai=raiz)
    for dx in (-0.4, 0.4):
        cilindro(0.09, 0.6, (dx, 0, 0.85), cor_corpo, 8, pai=raiz)
    return raiz


# pessoa escura com capuz
def hacker(loc, nome='hacker'):
    raiz = pessoa(loc, 'escuro', nome)
    cilindro(0.31, 0.25, (0, 0, 1.6), 'escuro', 10, pai=raiz)  # capuz
    return raiz


# carteira (dinheiro/cripto): corpo + fecho
def carteira(loc, cor, nome='carteira'):
    raiz = vazio(loc, nome)
    caixa((1.6, 0.5, 1.1), (0, 0, 0.55), cor, pai=raiz, chanfro=0.2)
    caixa((0.5, 0.56, 0.35), (0.55, 0, 0.6), 'grafite', pai=raiz, chanfro=0.06)
    return raiz


# torre de transmissão + 3 anéis (ondas de sinal) para animar
def antena(loc, nome='antena'):
    raiz = vazio(loc, nome)
    for dx, dy in ((-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3)):
        caixa((0.08, 0.08, 3.0), (dx * 0.6, dy * 0.6, 1.5), 'metal', pai=raiz, chanfro=0.02)
    esfera(0.18, (0, 0, 3.15), 'vermelho', pai=raiz)
    ondas = []
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.25 + i * 0.2, minor_radius=0.035, location=(loc[0], loc[1], loc[2] + 3.15))
        o = bpy.context.object; _fin(o, 'branco'); o.rotation_euler = (math.radians(90), 0, 0); ondas.append(o)
    return raiz, ondas                                           # devolve 2 valores (tupla): `r, ondas = antena(...)`


# cofre com porta articulada: devolve (raiz, porta); gire porta.rotation_euler z para abrir
def cofre(loc, nome='cofre', esc=1.0):
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((2.2, 2.0, 2.2), (0, 0, 1.1), 'cinza', pai=raiz, chanfro=0.12)
    dob = vazio((-0.9, -1.02, 1.1), nome + '_porta'); dob.parent = raiz
    caixa((1.8, 0.14, 1.8), (0.9, -0.04, 0), 'cinza_claro', pai=dob, chanfro=0.08)
    cilindro(0.32, 0.12, (0.9, -0.16, 0), 'ouro', 12, rot=(math.radians(90), 0, 0), pai=dob)
    return raiz, dob


# cadeado (segurança, bloqueio)
def cadeado(loc, nome='cadeado', esc=1.0):
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((0.8, 0.35, 0.7), (0, 0, 0.35), 'ouro', pai=raiz, chanfro=0.1)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.27, minor_radius=0.07, location=(0, 0, 0.75))
    o = bpy.context.object; _fin(o, 'metal'); o.rotation_euler = (math.radians(90), 0, 0); o.parent = raiz
    return raiz


# chave (acesso, aprovação)
def chave(loc, nome='chave'):
    raiz = vazio(loc, nome)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.05, location=(0, 0, 0))
    o = bpy.context.object; _fin(o, 'ouro'); o.rotation_euler = (math.radians(90), 0, 0); o.parent = raiz
    caixa((0.45, 0.06, 0.07), (0.32, 0, 0), 'ouro', pai=raiz, chanfro=0.01)
    caixa((0.06, 0.06, 0.14), (0.45, 0, -0.08), 'ouro', pai=raiz, chanfro=0.01)
    return raiz


# par de alianças entrelaçadas, em pé de frente para a câmera (casamento, união, parceria)
def aliancas(loc, esc=1.0, nome='aliancas'):
    """duas alianças 'ouro' (laranja da paleta) entrelaçadas; a da direita tem uma pedrinha creme no alto.
    Devolve (raiz, pedra); gire a raiz em z para elas brilharem, anime a pedra com cores()."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    for k, (x, giro) in enumerate(((-0.26, 20), (0.26, -20))):           # uma inclinada para cada lado, cruzando
        bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.075, major_segments=28, minor_segments=8,
                                         location=(x, 0, 0))
        o = bpy.context.object; _fin(o, 'ouro', nome=f'{nome}_{k}')
        o.rotation_euler = (math.radians(90), math.radians(giro), 0); o.parent = raiz
    pedra = cilindro(0.09, 0.08, (0.26 + 0.42 * math.sin(math.radians(20)), 0, 0.42 * math.cos(math.radians(20)) + 0.08),
                     'creme', 6, nome=f'{nome}_pedra', pai=raiz)
    return raiz, pedra


# moeda dourada (em pé ou deitada)
def moeda(loc, nome='moeda', deitada=False):
    rot = (0, 0, 0) if deitada else (math.radians(90), 0, 0)
    o = cilindro(0.3, 0.09, loc, 'ouro', 14, rot=rot, nome=nome, chanfro=0.02)
    return o


# pilha de n moedas deitadas (devolve a lista de moedas)
def pilha_moedas(loc, n, nome='pilha'):
    return [moeda((loc[0] + random.uniform(-0.03, 0.03), loc[1], 0.05 + i * 0.1 + loc[2]), f'{nome}{i}', deitada=True) for i in range(n)]


# cabo/fio passando pelos pontos dados (curva com espessura); anime com crescer_cabo
def cabo(pontos, cor='laranja', raio=0.07, nome='cabo'):
    c = bpy.data.curves.new(nome, 'CURVE'); c.dimensions = '3D'
    sp = c.splines.new('POLY'); sp.points.add(len(pontos) - 1)
    for p, (x, y, z) in zip(sp.points, pontos):
        p.co = (x, y, z, 1)
    c.bevel_depth = raio; c.bevel_resolution = 2
    o = bpy.data.objects.new(nome, c); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat(COR[cor] if isinstance(cor, str) else cor))
    return o


# ---------- animações (cada uma registra seu som) ----------
# Todas recebem o objeto e o tempo em SEGUNDOS, gravam keyframes e (quando faz sentido) agendam um som.
def surgir(o, t, dur=0.45, final=None, som_tipo='pop'):
    # nasce do tamanho zero no instante t, passa um pouco do tamanho final (115%) e assenta: efeito "pop"
    final = final or tuple(o.scale)
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=1); o.keyframe_insert('scale', frame=f(t))
    o.scale = tuple(v * 1.15 for v in final); o.keyframe_insert('scale', frame=f(t + dur * 0.65))
    o.scale = final; o.keyframe_insert('scale', frame=f(t + dur))
    if som_tipo:
        som(t, som_tipo)


def sumir(o, t, dur=0.25):
    # encolhe até sumir
    o.keyframe_insert('scale', frame=f(t))
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=f(t + dur))


def subir_do_chao(o, t, dur=0.7):
    # cresce só na altura (z), como se brotasse do chão
    alvo = tuple(o.scale)
    o.scale = (alvo[0], alvo[1], 0.001)
    o.keyframe_insert('scale', frame=1); o.keyframe_insert('scale', frame=f(t))
    o.scale = alvo; o.keyframe_insert('scale', frame=f(t + dur))
    som(t, 'sobe')


def mover(o, t0, t1, ate, prop='location', som_tipo=None):
    # anima qualquer propriedade (padrão: posição) do valor atual até `ate`, entre t0 e t1
    o.keyframe_insert(prop, frame=f(t0))
    setattr(o, prop, ate); o.keyframe_insert(prop, frame=f(t1))   # setattr(o, "location", v) = o.location = v (por nome, como reflection)
    if som_tipo:
        som(t0, som_tipo)


def voar(o, t0, dur, ate, altura=1.5):
    """arco de um ponto a outro (moedas indo embora)"""
    a = o.location.copy()
    o.keyframe_insert('location', frame=f(t0))
    o.location = ((a[0] + ate[0]) / 2, (a[1] + ate[1]) / 2, max(a[2], ate[2]) + altura)
    o.keyframe_insert('location', frame=f(t0 + dur / 2))
    o.location = ate; o.keyframe_insert('location', frame=f(t0 + dur))


def trocar_cor(o, t, cor):
    # muda a cor do objeto no instante t (transição de 0,25 s)
    cor = COR[cor] if isinstance(cor, str) else cor
    novo = bpy.data.materials.new(o.name + '_m'); novo.diffuse_color = o.data.materials[0].diffuse_color
    o.data.materials[0] = novo
    novo.keyframe_insert('diffuse_color', frame=1); novo.keyframe_insert('diffuse_color', frame=f(t))
    novo.diffuse_color = (*cor, 1); novo.keyframe_insert('diffuse_color', frame=f(t + 0.25))


def piscar(o, t, n=3, cor='vermelho'):
    # pisca n vezes numa cor de alerta e volta à cor original (+ som de alerta)
    base = tuple(o.data.materials[0].diffuse_color)[:3]
    novo = bpy.data.materials.new(o.name + '_p'); novo.diffuse_color = (*base, 1); o.data.materials[0] = novo
    novo.keyframe_insert('diffuse_color', frame=1)
    for i in range(n):
        for k, c in ((0, cor), (0.2, base)):
            novo.diffuse_color = (*(COR[c] if isinstance(c, str) else c), 1)
            novo.keyframe_insert('diffuse_color', frame=f(t + i * 0.4 + k))
    som(t, 'alerta')


def crescer_cabo(o, t0, t1):
    # o cabo "se desenha" do começo ao fim entre t0 e t1
    o.data.bevel_factor_end = 0; o.data.keyframe_insert('bevel_factor_end', frame=f(t0))
    o.data.bevel_factor_end = 1; o.data.keyframe_insert('bevel_factor_end', frame=f(t1))


def camera(chaves, lente=35):
    """chaves: (t, posicao, alvo). Som de whoosh em cada troca de plano (distância > 3)."""
    alvo = vazio(chaves[0][2], 'alvo_cam')
    bpy.ops.object.camera_add(location=chaves[0][1])
    cam = bpy.context.object; cam.data.lens = lente; cam.data.clip_end = 300
    c = cam.constraints.new('TRACK_TO'); c.target = alvo
    c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam
    ant = None
    for t, pos, alv, *extra in chaves:                          # *extra = "o resto" (a lente, se a chave tiver 4 itens)
        if ant and math.dist(ant, pos) > 3:                     # câmera andou muito = troca de plano -> whoosh
            som(max(t - 0.7, 0), 'whoosh')
        cam.location, alvo.location = pos, alv
        cam.data.lens = extra[0] if extra else lente
        cam.keyframe_insert('location', frame=f(t)); alvo.keyframe_insert('location', frame=f(t))
        cam.data.keyframe_insert('lens', frame=f(t))
        ant = pos
    return cam


# ---------- cenários fechados (sem horizonte) ----------
# Um cenário é uma "sala": piso, paredes, objetos de fundo ligados ao tema e o centro livre para a ação.
# Convenção: a câmera fica em y negativo olhando para +y; a parede do fundo fica em y = y_fundo.
# vaso com planta (decoração dos cenários; "_" = uso interno)
def _planta(loc, esc=1.0):
    x, y = loc
    cilindro(0.35 * esc, 0.6 * esc, (x, y, 0.3 * esc), 'grafite', 10)
    esfera(0.55 * esc, (x, y, 0.95 * esc), 'folha', sub=1)
    esfera(0.4 * esc, (x + 0.2 * esc, y - 0.1, 1.35 * esc), 'folha2', sub=1)


def cenario_banco(cofre_x=2.6, caixa_x=-2.6, larg=16, prof=14, alt=6.5, y_fundo=5.5):
    """Agência bancária: piso de mármore, paredes, teto, porta de cofre no fundo e balcão de caixa."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    # piso xadrez
    t = 2.0
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2), int(t))):
        for j, y in enumerate(range(int(pi), int(pf), int(t))):
            cor = COR['cinza'] if (i + j) % 2 else COR['fundo']
            caixa((t, t, 0.06), (x + t / 2, y + t / 2, -0.03), cor, chanfro=0.03)
    parede, rodape = COR['cinza'], COR['grafite']
    caixa((larg, 0.3, alt), (0, pf, alt / 2), parede, chanfro=0.02)
    caixa((larg, 0.34, 1.1), (0, pf - 0.03, 0.55), rodape, chanfro=0.03)
    for sx in (-1, 1):
        caixa((0.3, prof, alt), (sx * larg / 2, (pi + pf) / 2, alt / 2), parede, chanfro=0.02)
        caixa((0.34, prof, 1.1), (sx * (larg / 2 - 0.03), (pi + pf) / 2, 0.55), rodape, chanfro=0.03)
    for cx in (-6.2, 6.2):
        cilindro(0.35, alt, (cx, pf - 1.4, alt / 2), 'cinza_claro', 12)
        cilindro(0.5, 0.25, (cx, pf - 1.4, 0.12), 'grafite', 12)
    # porta de cofre redonda na parede do fundo
    vy = pf - 0.25
    cilindro(2.0, 0.3, (cofre_x, vy, 2.3), 'grafite', 32, rot=(math.radians(90), 0, 0))
    cilindro(1.7, 0.35, (cofre_x, vy - 0.12, 2.3), 'metal', 32, rot=(math.radians(90), 0, 0))
    cilindro(0.35, 0.2, (cofre_x, vy - 0.35, 2.3), 'ouro', 16, rot=(math.radians(90), 0, 0))
    for a in (0, 60, 120):
        o = caixa((1.6, 0.08, 0.1), (cofre_x, vy - 0.4, 2.3), 'ouro', chanfro=0.02)
        o.rotation_euler = (0, math.radians(a), 0)
    for dz in (-1.2, 1.2):
        cilindro(0.12, 0.3, (cofre_x - 1.75, vy - 0.2, 2.3 + dz * 0.7), 'escuro', 10, rot=(math.radians(90), 0, 0))
    # balcão do caixa
    by = pf - 1.6
    caixa((4.2, 1.0, 1.15), (caixa_x, by, 0.58), rodape, chanfro=0.06)
    caixa((4.4, 1.15, 0.1), (caixa_x, by, 1.2), 'cinza_claro', chanfro=0.03)
    caixa((4.2, 0.06, 1.1), (caixa_x, by + 0.2, 1.8), 'frio', chanfro=0.0)
    caixa((0.7, 0.08, 0.45), (caixa_x - 1.0, by + 0.35, 1.55), 'escuro', chanfro=0.02)
    caixa((0.62, 0.02, 0.36), (caixa_x - 1.0, by + 0.3, 1.56), 'destaque', chanfro=0.0)
    caixa((2.4, 0.1, 0.5), (caixa_x, pf - 0.2, 3.9), 'ouro', chanfro=0.03)  # placa dourada
    # decoração
    _planta((-larg / 2 + 0.9, pf - 0.9)); _planta((larg / 2 - 0.9, pf - 0.9))
    _planta((-larg / 2 + 0.9, pi + 4)); _planta((larg / 2 - 0.9, pi + 4))
    for px in (-6.5, -4.5):
        cilindro(0.08, 1.0, (px, -2.5, 0.5), 'ouro', 8)
    cabo([(-6.5, -2.5, 0.9), (-5.5, -2.5, 0.7), (-4.5, -2.5, 0.9)], 'vermelho', 0.05, 'fila')
    caixa((2.2, 0.6, 0.45), (6.0, -2.0, 0.23), 'grafite', chanfro=0.06)  # banco de espera
    caixa((2.2, 0.15, 0.6), (6.0, -1.75, 0.7), 'grafite', chanfro=0.04)


# ---------- v3: elementos de explicação (inspirados em perfis tech) ----------
CHIPS = []      # {"t","fim","texto","cor"}  selo de status (ex.: "● EXPOSTA")
TERMINAL = []   # {"t","fim","texto"}        janela de terminal com digitação
CONTADOR = {}   # {"rotulo": "PASSO", "total": n, "marcas": [t1, t2, ...]}
# chip/terminal/contador/rotulo NÃO desenham nada no 3D: só registram; o monta.py desenha em 2D por cima do vídeo.


# selo de status (caixa branca com bolinha colorida) desenhado pelo monta.py
def chip(t, fim, texto, cor='vermelho'):
    CHIPS.append({'t': round(t, 2), 'fim': round(fim, 2), 'texto': texto.upper(), 'cor': cor})


# janela de terminal com digitação, desenhada pelo monta.py
def terminal(t, fim, texto):
    TERMINAL.append({'t': round(t, 2), 'fim': round(fim, 2), 'texto': texto})


# contador "PASSO 2/5" no canto; marcas = instantes em que cada passo começa
def contador(rotulo, marcas):
    CONTADOR.update({'rotulo': rotulo.upper(), 'total': len(marcas), 'marcas': [round(m, 2) for m in marcas]})


def placa(texto, loc, rot_z=0.0, larg=None, pai=None, tam=0.32):
    """plaqueta creme com texto escuro, presa no objeto (ex.: 'QUENTE', 'LLM')"""
    larg = larg or max(0.9, len(texto) * tam * 0.62 + 0.3)
    if pai is None:   # placa solta no chão: o loc z é o centro dela; se ficar baixo, metade afunda no piso e o texto sai cortado
        loc = (loc[0], loc[1], max(loc[2], tam * 0.8 + 0.04))   # trava: a borda de baixo nunca passa do chão
    raiz = vazio(loc, 'placa_' + texto)
    raiz.rotation_euler = (math.radians(90), 0, math.radians(rot_z))
    caixa((larg, tam * 1.6, 0.06), (0, 0, 0), 'creme', pai=raiz, chanfro=0.03)
    bpy.ops.object.text_add(location=(0, 0, 0.04))
    o = bpy.context.object
    o.data.body = texto.upper(); o.data.size = tam; o.data.extrude = 0.01
    o.data.align_x = 'CENTER'; o.data.align_y = 'CENTER'
    o.data.materials.append(mat(COR['grafite'])); o.parent = raiz
    if pai:
        raiz.parent = pai
    return raiz


def foco(loc, t0, t1, cor='destaque'):
    """losango que aparece sobre o objeto em destaque, flutuando e girando"""
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.28, depth=0.4, location=(0, 0, 0.2))
    cima = bpy.context.object
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.28, depth=0.4, location=(0, 0, -0.2), rotation=(math.pi, 0, 0))
    baixo = bpy.context.object
    bpy.ops.object.select_all(action='DESELECT'); cima.select_set(True); baixo.select_set(True)
    bpy.context.view_layer.objects.active = cima; bpy.ops.object.join()
    g = _fin(cima, cor); g.location = loc
    surgir(g, t0, 0.35, som_tipo='ding')
    for k in range(int((t1 - t0) / 0.8) + 1):
        tt = t0 + 0.4 + k * 0.8
        g.location = (loc[0], loc[1], loc[2] + (0.15 if k % 2 else 0)); g.keyframe_insert('location', frame=f(tt))
    g.rotation_euler = (0, 0, 0); g.keyframe_insert('rotation_euler', frame=f(t0))
    g.rotation_euler = (0, 0, math.radians(90 * (t1 - t0))); g.keyframe_insert('rotation_euler', frame=f(t1))
    sumir(g, t1)
    return g


# ---------- v4: laboratório e peças de ciência ----------
def cenario_laboratorio(larg=16, prof=14, alt=6.5, y_fundo=5.5):
    """Laboratório fechado: piso de placas, bancadas com monitores e vidrarias no fundo,
    estante, luminárias no teto. O centro fica livre para a maquete do tema."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    t = 2.0
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2), int(t))):
        for j, y in enumerate(range(int(pi), int(pf), int(t))):
            cor = COR['fundo'] if (i + j) % 2 else COR['grafite']
            caixa((t - 0.04, t - 0.04, 0.06), (x + t / 2, y + t / 2, -0.03), cor, chanfro=0.02)
    parede, rodape = COR['cinza'], COR['grafite']
    caixa((larg, 0.3, alt), (0, pf, alt / 2), parede, chanfro=0.02)
    caixa((larg, 0.34, 0.5), (0, pf - 0.03, 0.25), rodape, chanfro=0.03)
    for sx in (-1, 1):
        caixa((0.3, prof, alt), (sx * larg / 2, (pi + pf) / 2, alt / 2), parede, chanfro=0.02)
    # bancadas no fundo, com monitores e vidrarias
    for bx in (-4.6, 4.6):
        by = pf - 0.9
        caixa((4.4, 1.2, 1.0), (bx, by, 0.5), rodape, chanfro=0.06)
        caixa((4.6, 1.35, 0.1), (bx, by, 1.05), 'cinza_claro', chanfro=0.03)
        for k, mx in enumerate((-1.2, 0.3)):
            caixa((1.2, 0.1, 0.8), (bx + mx, by + 0.3, 1.65), 'grafite', chanfro=0.03)
            caixa((1.04, 0.02, 0.64), (bx + mx, by + 0.24, 1.66), 'frio', chanfro=0.0)
            cilindro(0.06, 0.3, (bx + mx, by + 0.32, 1.22), 'grafite', 8)
        for k in range(3):
            cilindro(0.12, 0.42, (bx + 1.4 + k * 0.32, by - 0.25, 1.31), 'cinza_claro', 10)
            cilindro(0.1, 0.16, (bx + 1.4 + k * 0.32, by - 0.25, 1.2), 'frio', 10)
    # quadro na parede do fundo, entre as bancadas
    caixa((3.2, 0.08, 1.9), (0, pf - 0.2, 3.3), 'grafite', chanfro=0.03)
    caixa((3.0, 0.02, 1.7), (0, pf - 0.25, 3.3), 'verde', chanfro=0.0)
    # estantes laterais
    for sx in (-1, 1):
        x = sx * (larg / 2 - 0.5)
        caixa((0.7, 2.6, 3.4), (x, pf - 3.2, 1.7), rodape, chanfro=0.04)
        for z in (0.9, 1.9, 2.9):
            caixa((0.74, 2.5, 0.06), (x, pf - 3.2, z), 'cinza_claro', chanfro=0.0)
            for k in range(4):
                caixa((0.4, 0.3, 0.5), (x, pf - 4.2 + k * 0.62, z + 0.28), ('cinza', 'frio', 'cinza_claro', 'cinza')[k], chanfro=0.04)
    # luminárias
    for lx in (-4, 0, 4):
        caixa((2.4, 0.5, 0.1), (lx, 0, alt - 0.4), 'creme', chanfro=0.03)
        cilindro(0.03, 0.4, (lx, 0, alt - 0.2), 'grafite', 6)
    caixa((larg, prof, 0.2), (0, (pi + pf) / 2, alt), 'grafite', chanfro=0.0)


def cenario_quarto_gamer(larg=16, prof=14, alt=6.0, y_fundo=5.5):
    """Quarto gamer fechado: piso de tábuas, TV grande na parede do fundo sobre um rack com console,
    sofá à esquerda, estante de jogos (capas lisas, sem marcas) à direita, tapete e pôsteres.
    O centro fica livre para a explicação; o LED do console é o único laranja do cenário."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    # piso de tábuas
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2))):
        cor = COR['grafite'] if i % 2 else COR['fundo']
        caixa((0.97, prof, 0.06), (x + 0.5, (pi + pf) / 2, -0.03), cor, chanfro=0.02)
    parede, rodape = COR['cinza'], COR['grafite']
    caixa((larg, 0.3, alt), (0, pf, alt / 2), parede, chanfro=0.02)
    caixa((larg, 0.34, 0.3), (0, pf - 0.03, 0.15), rodape, chanfro=0.03)
    for sx in (-1, 1):
        caixa((0.3, prof, alt), (sx * larg / 2, (pi + pf) / 2, alt / 2), parede, chanfro=0.02)
    # rack baixo + console + TV
    caixa((5.0, 0.9, 0.7), (0, pf - 0.7, 0.35), rodape, chanfro=0.05)
    caixa((5.1, 1.0, 0.06), (0, pf - 0.7, 0.72), 'cinza_claro', chanfro=0.02)
    caixa((0.9, 0.7, 0.18), (-1.6, pf - 0.7, 0.84), 'grafite', chanfro=0.05)
    caixa((0.12, 0.02, 0.04), (-1.6, pf - 1.06, 0.84), 'destaque', chanfro=0.0)
    for k in range(2):
        caixa((0.5, 0.3, 0.1), (1.3 + k * 0.7, pf - 0.8, 0.8), 'grafite', chanfro=0.04)
    caixa((4.6, 0.12, 2.6), (0, pf - 0.2, 2.6), 'grafite', chanfro=0.04)
    caixa((4.36, 0.02, 2.36), (0, pf - 0.27, 2.6), 'frio', chanfro=0.0)
    cilindro(0.02, 0.6, (-2.9, pf - 0.4, 0.4), 'grafite', 6)
    # pôsteres
    for px in (-5.2, 5.2):
        caixa((1.4, 0.06, 2.0), (px, pf - 0.18, 3.4), 'grafite', chanfro=0.02)
        caixa((1.2, 0.02, 1.8), (px, pf - 0.22, 3.4), ('frio', 'cinza_claro')[px > 0], chanfro=0.0)
    # sofá à esquerda, de lado
    sx0 = -larg / 2 + 1.3
    caixa((1.4, 3.6, 0.5), (sx0, 0.2, 0.35), 'frio', chanfro=0.12)
    caixa((0.45, 3.6, 1.1), (sx0 - 0.5, 0.2, 0.75), 'frio', chanfro=0.12)
    for dy in (-1.95, 2.35):
        caixa((1.4, 0.4, 0.75), (sx0, dy, 0.5), 'frio', chanfro=0.12)
    caixa((0.5, 0.9, 0.5), (sx0 + 0.15, -0.6, 0.85), 'cinza_claro', chanfro=0.12)
    # estante de jogos à direita
    ex = larg / 2 - 0.5
    caixa((0.7, 3.0, 3.6), (ex, pf - 3.0, 1.8), rodape, chanfro=0.04)
    for z in (0.8, 1.8, 2.8):
        caixa((0.74, 2.9, 0.06), (ex, pf - 3.0, z), 'cinza_claro', chanfro=0.0)
        for k in range(9):
            caixa((0.42, 0.08, 0.56), (ex - 0.05, pf - 4.3 + k * 0.29, z + 0.31),
                  ('grafite', 'frio', 'cinza_claro', 'cinza')[(k + int(z)) % 4], chanfro=0.01)
    # tapete e luminária
    cilindro(3.6, 0.03, (0, -0.4, 0.02), 'grafite', 24, chanfro=0.0)
    cilindro(0.5, 0.25, (0, 0, alt - 0.25), 'creme', 12)
    caixa((larg, prof, 0.2), (0, (pi + pf) / 2, alt), 'grafite', chanfro=0.0)


def seta(loc, comp=1.6, rot_z=0.0, cor='cinza_claro', nome='seta'):
    """seta grossa deitada (vento, corrente, direção). rot_z em graus; 0 = aponta para +x"""
    raiz = vazio(loc, nome); raiz.rotation_euler = (0, 0, math.radians(rot_z))
    caixa((comp * 0.7, 0.28, 0.12), (-comp * 0.1, 0, 0), cor, pai=raiz, chanfro=0.04)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.4, depth=0.12, location=(comp * 0.25 + 0.12, 0, 0))
    o = bpy.context.object; _fin(o, cor, pai=raiz); o.rotation_euler = (0, 0, math.radians(-90))
    return raiz


def nuvem(loc, esc=1.0, cor='cinza_claro', nome='nuvem'):
    """nuvem low-poly de três bolas (chuva, clima)"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    for dx, dz, r in ((-0.45, 0, 0.42), (0.1, 0.15, 0.55), (0.6, -0.02, 0.4)):
        esfera(r, (dx, 0, dz), cor, pai=raiz, sub=1)
    return raiz


def gotas(loc, n=6, nome='gota'):
    """gotas de chuva (pequenos cones invertidos) espalhadas sob um ponto; devolve a lista"""
    out = []
    for i in range(n):
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.1, depth=0.3,
                                        location=(loc[0] - 0.5 + (i % 3) * 0.5, loc[1] + (i // 3) * 0.3 - 0.15, loc[2]),
                                        rotation=(math.pi, 0, 0))
        out.append(_fin(bpy.context.object, 'frio', f'{nome}{i}'))
    return out


def globo(loc, r=1.5, nome='globo'):
    """planeta low-poly: oceano frio com continentes em bolhas. Devolve a raiz (gire rotation_euler z)."""
    raiz = vazio(loc, nome)
    esfera(r, (0, 0, 0), 'frio', pai=raiz, sub=3)
    random.seed(7)
    for _ in range(9):
        a = random.uniform(0, 2 * math.pi); b = random.uniform(-0.9, 0.9)
        p = (math.cos(a) * math.cos(b) * r * 0.82, math.sin(a) * math.cos(b) * r * 0.82, math.sin(b) * r * 0.82)
        esfera(r * random.uniform(0.28, 0.42), p, 'verde2', pai=raiz, sub=1).scale = (1, 1, 0.55)
    return raiz


def satelite(loc, esc=1.0, nome='satelite'):
    """satélite/telescópio: corpo cilíndrico, tubo do telescópio e dois painéis solares. Filho [0] é o corpo."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    cilindro(0.28, 0.9, (0, 0, 0), 'cinza_claro', 10, rot=(0, math.radians(90), 0), pai=raiz)
    cilindro(0.2, 0.5, (0.65, 0, 0), 'grafite', 10, rot=(0, math.radians(90), 0), pai=raiz)
    for sy in (-1, 1):
        caixa((0.5, 0.9, 0.04), (0, sy * 0.85, 0), 'frio', pai=raiz, chanfro=0.01)
        caixa((0.06, 0.4, 0.06), (0, sy * 0.32, 0), 'grafite', pai=raiz, chanfro=0.0)
    return raiz


def cores(o, chaves, trans=0.25):
    """várias trocas de cor no mesmo objeto: chaves = [(t, cor), ...] em ordem (trocar_cor só aceita uma)"""
    base = tuple(o.data.materials[0].diffuse_color)
    novo = bpy.data.materials.new(o.name + '_c'); novo.diffuse_color = base; o.data.materials[0] = novo
    novo.keyframe_insert('diffuse_color', frame=1)
    for t, cor in chaves:
        novo.keyframe_insert('diffuse_color', frame=f(t))
        novo.diffuse_color = (*(COR[cor] if isinstance(cor, str) else cor), 1)
        novo.keyframe_insert('diffuse_color', frame=f(t + trans))


# ---------- v5: cenários abertos (exceção: quando o próprio tema É o ambiente) ----------
def cenario_mar(nivel=0.0, tam=220, seed=3):
    """Mar aberto até o horizonte: superfície low-poly com ondulação leve e ilhas ao longe.
    Use quando o tema acontece no oceano (El Niño, correntes, navios). nivel = altura da água."""
    bpy.context.scene.world.color = COR['fundo']
    random.seed(seed)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=70, y_subdivisions=70, size=tam, location=(0, 0, nivel))
    o = bpy.context.object
    for v in o.data.vertices:
        d = math.hypot(v.co.x, v.co.y)
        v.co.z = random.uniform(-0.06, 0.06) * (1 + min(d, 40) / 10)
    for p in o.data.polygons:
        p.use_smooth = False
    _fin(o, 'frio', 'mar')
    for x, y, e in ((-38, 60, 4.0), (-22, 75, 2.5), (30, 68, 3.5), (52, 85, 2.2)):
        esfera(e, (x, y, nivel - e * 0.45), 'verde2', sub=1).scale = (1.6, 1.0, 0.5)


def cenario_espaco(n=320, raio=70, seed=5, com_lua=True):
    """Espaço sideral: fundo escuro com estrelas espalhadas e uma lua ao longe.
    Use quando o tema acontece fora da Terra (satélites, foguetes, planetas)."""
    bpy.context.scene.world.color = COR['grafite']
    random.seed(seed)
    for k in range(n):
        a = random.uniform(-math.pi * 0.9, -math.pi * 0.1 + 2 * math.pi)
        b = random.uniform(-0.7, 1.2)
        d = raio * random.uniform(0.85, 1.15)
        p = (math.cos(a) * math.cos(b) * d, abs(math.sin(a)) * math.cos(b) * d + 10, math.sin(b) * d)
        o = esfera(random.uniform(0.12, 0.3), p, 'creme' if k % 5 else 'cinza_claro', sub=1)
    if not com_lua:   # com_lua=False: sem a lua de fundo (quando a própria Lua é a peça da cena)
        return
    lua = esfera(5.0, (34, 80, 26), 'cinza_claro', 'lua', sub=2)
    for dx, dz, r in ((-1.8, 1.2, 1.1), (1.5, -1.0, 0.8), (0.4, 2.4, 0.6)):
        esfera(r, (34 + dx, 80 - 4.6, 26 + dz), 'cinza', sub=1).scale = (1, 0.35, 1)


# ---------- v6: supermercado e cadeia de frio ----------
def _gondola(x, y, comp, rot_z=0.0, seed=1):
    """gôndola baixa de produtos (prateleiras com caixinhas)"""
    random.seed(seed)
    raiz = vazio((x, y, 0), 'gondola'); raiz.rotation_euler = (0, 0, math.radians(rot_z))
    caixa((comp, 0.9, 2.0), (0, 0, 1.0), 'grafite', pai=raiz, chanfro=0.04)
    for z in (0.45, 1.05, 1.65):
        caixa((comp + 0.05, 1.0, 0.06), (0, 0, z), 'cinza_claro', pai=raiz, chanfro=0.0)
        n = int(comp / 0.45)
        for k in range(n):
            for sy in (-1, 1):
                h = random.uniform(0.3, 0.45)
                caixa((0.36, 0.32, h), (-comp / 2 + 0.25 + k * 0.45, sy * 0.28, z + h / 2 + 0.03),
                      random.choice(('cinza', 'frio', 'creme', 'cinza_claro')), pai=raiz, chanfro=0.03)
    return raiz


def cenario_supermercado(larg=16, prof=14, alt=6.0, y_fundo=5.5):
    """Supermercado fechado: piso de placas, parede do fundo com freezers verticais de porta de vidro,
    gôndolas de produtos nas laterais, placas de corredor e luminárias. O centro fica livre."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    t = 2.0
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2), int(t))):
        for j, y in enumerate(range(int(pi), int(pf), int(t))):
            cor = COR['cinza'] if (i + j) % 2 else COR['fundo']
            caixa((t - 0.04, t - 0.04, 0.06), (x + t / 2, y + t / 2, -0.03), cor, chanfro=0.02)
    parede, rodape = COR['cinza'], COR['grafite']
    caixa((larg, 0.3, alt), (0, pf, alt / 2), parede, chanfro=0.02)
    for sx in (-1, 1):
        caixa((0.3, prof, alt), (sx * larg / 2, (pi + pf) / 2, alt / 2), parede, chanfro=0.02)
    # freezers verticais de porta de vidro no fundo
    fy = pf - 0.75
    caixa((larg - 1.0, 1.2, 2.7), (0, fy, 1.35), rodape, chanfro=0.05)
    n = 6; w = (larg - 1.6) / n
    for k in range(n):
        x = -(larg - 1.6) / 2 + w / 2 + k * w
        caixa((w - 0.18, 0.06, 2.2), (x, fy - 0.62, 1.35), 'frio', chanfro=0.0)
        for z in (0.75, 1.35, 1.95):
            for q in range(3):
                caixa((0.34, 0.3, 0.32), (x - w / 3 + q * w / 3, fy - 0.3, z), ('creme', 'cinza_claro', 'cinza')[(k + q) % 3], chanfro=0.03)
        caixa((0.06, 0.08, 0.6), (x + w / 2 - 0.3, fy - 0.68, 1.4), 'cinza_claro', chanfro=0.02)
    caixa((larg - 1.0, 0.1, 0.5), (0, pf - 0.2, 3.3), 'creme', chanfro=0.03)   # faixa "congelados"
    # gôndolas laterais
    for sx in (-1, 1):
        _gondola(sx * (larg / 2 - 1.2), pf - 5.5, 4.5, rot_z=90, seed=3 + sx)
    # placas de corredor penduradas
    for px in (-4.5, 4.5):
        cilindro(0.03, 1.2, (px, 0.5, alt - 0.6), 'grafite', 6)
        caixa((1.8, 0.08, 0.6), (px, 0.5, alt - 1.4), 'destaque_escuro', chanfro=0.03)
    # luminárias
    for lx in (-4, 0, 4):
        caixa((2.6, 0.4, 0.1), (lx, -1.0, alt - 0.3), 'creme', chanfro=0.03)
    caixa((larg, prof, 0.2), (0, (pi + pf) / 2, alt), 'grafite', chanfro=0.0)


def freezer(loc, esc=1.0, nome='freezer'):
    """freezer horizontal (ilha) com tampa de vidro e produtos dentro.
    Devolve (raiz, vidro, produtos): troque a cor do vidro para mostrar o aquecimento; produtos é uma lista."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((3.0, 1.6, 0.9), (0, 0, 0.45), 'cinza_claro', pai=raiz, chanfro=0.08)
    caixa((3.0, 1.62, 0.12), (0, 0, 0.12), 'grafite', pai=raiz, chanfro=0.03)
    caixa((2.7, 1.3, 0.05), (0, 0, 0.88), 'grafite', pai=raiz, chanfro=0.0)
    produtos = []
    for i in range(8):
        p = caixa((0.55, 0.5, 0.22), (-1.05 + (i % 4) * 0.7, -0.3 + (i // 4) * 0.6, 1.0),
                  ('creme', 'destaque_escuro', 'cinza', 'creme')[i % 4], nome=f'{nome}_prod{i}', pai=raiz, chanfro=0.04)
        produtos.append(p)
    vidro = caixa((2.8, 1.4, 0.04), (0, 0, 1.22), 'frio', nome=f'{nome}_vidro', pai=raiz, chanfro=0.0)
    for sx in (-1, 1):
        caixa((0.08, 1.5, 0.12), (sx * 1.44, 0, 1.2), 'cinza', pai=raiz, chanfro=0.02)
    return raiz, vidro, produtos


def central(loc, nome='central'):
    """armário da central de controle da refrigeração: tela, botões e LEDs. Devolve (raiz, tela)."""
    raiz = vazio(loc, nome)
    caixa((1.2, 0.7, 2.3), (0, 0, 1.15), 'grafite', pai=raiz, chanfro=0.06)
    tela = caixa((0.9, 0.04, 0.6), (0, -0.37, 1.7), 'frio', nome=f'{nome}_tela', pai=raiz, chanfro=0.0)
    for k in range(3):
        esfera(0.06, (-0.3 + k * 0.3, -0.37, 1.2), ('verde2', 'destaque', 'verde2')[k], pai=raiz, sub=1)
    for z in (0.5, 0.75):
        caixa((0.9, 0.04, 0.12), (0, -0.37, z), 'cinza', pai=raiz, chanfro=0.0)
    return raiz, tela


def termometro(loc, esc=1.0, nome='termometro'):
    """termômetro grande de pé. Devolve (raiz, coluna): a coluna cresce em scale z a partir da base."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((0.5, 0.2, 2.4), (0, 0, 1.5), 'creme', pai=raiz, chanfro=0.12)
    esfera(0.32, (0, -0.05, 0.35), 'frio', pai=raiz, sub=2)
    for z in range(5):
        caixa((0.14, 0.04, 0.03), (0.16, -0.11, 0.9 + z * 0.42), 'grafite', pai=raiz, chanfro=0.0)
    base = vazio((0, -0.16, 0.55), nome + '_base'); base.parent = raiz
    coluna = caixa((0.18, 0.08, 2.0), (0, 0, 1.0), 'destaque_escuro', nome=nome + '_col', pai=base, chanfro=0.03)
    base.scale = (1, 1, 0.25)
    return raiz, base


# ---------- v6: celular e satélite direct-to-cell ----------
def celular(loc, esc=1.0, nome='celular'):
    """smartphone em pé, de frente para a câmera (-y): corpo grafite, tela fria, câmera e alto-falante.
    Devolve (raiz, tela); anime a tela com cores()/piscar()."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((0.78, 0.1, 1.55), (0, 0, 0.78), 'grafite', pai=raiz, chanfro=0.09)
    tela = caixa((0.66, 0.02, 1.32), (0, -0.055, 0.8), 'frio', pai=raiz, chanfro=0.04)
    caixa((0.2, 0.02, 0.035), (0, -0.065, 1.44), 'grafite', pai=raiz, chanfro=0.0)
    esfera(0.035, (0.2, -0.065, 1.44), 'grafite', pai=raiz, sub=1)
    return raiz, tela


def satelite_dtc(loc, esc=1.0, nome='satelite_dtc'):
    """satélite de celular direto (estilo Starlink): corpo chato, antena plana grande embaixo (virada para a Terra,
    em placas) e dois painéis solares compridos. Devolve (raiz, antena); a antena é o 'miolo' (cores/escala)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((1.0, 0.7, 0.18), (0, 0, 0), 'cinza_claro', pai=raiz, chanfro=0.04)
    antena = vazio((0, 0, -0.16), nome + '_antena'); antena.parent = raiz
    caixa((1.3, 1.1, 0.05), (0, 0, 0), 'grafite', pai=antena, chanfro=0.015)
    for i in range(4):
        for j in range(3):
            caixa((0.28, 0.3, 0.03), (-0.48 + i * 0.32, -0.36 + j * 0.36, -0.03), 'cinza', pai=antena, chanfro=0.01)
    for sx in (-1, 1):
        caixa((0.5, 0.06, 0.06), (sx * 0.75, 0, 0.02), 'grafite', pai=raiz, chanfro=0.0)
        caixa((1.5, 0.6, 0.03), (sx * 1.75, 0, 0.02), 'frio', pai=raiz, chanfro=0.01)
    return raiz, antena


# ---------- v6: comunicação no espaço profundo ----------
def _prato(r, cor, pai, loc=(0, 0, 0), rot=(0, 0, 0), nome=None):
    """prato parabólico low-poly (cone raso, boca para +z local antes da rotação)"""
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r * 0.18, radius2=r, depth=r * 0.32, location=loc, rotation=rot)
    o = bpy.context.object
    for p in o.data.polygons:
        p.use_smooth = False
    _fin(o, cor, nome, pai)
    return o


def sonda(loc, esc=1.0, nome='sonda'):
    """sonda de espaço profundo (estilo Voyager): prato grande, corpo de 10 lados, haste longa do magnetômetro
    e haste com 3 cilindros de energia. O prato aponta para -y (gire a raiz para mirar). Devolve (raiz, prato)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    prato = _prato(1.0, 'creme', raiz, rot=(math.radians(90), 0, 0), nome=nome + '_prato')
    prato.location = (0, -0.25, 0)
    cilindro(0.06, 0.5, (0, -0.55, 0), 'cinza_claro', 6, rot=(math.radians(90), 0, 0), pai=raiz)
    cilindro(0.55, 0.38, (0, 0.2, 0), 'grafite', 10, rot=(math.radians(90), 0, 0), pai=raiz)
    caixa((3.2, 0.05, 0.05), (1.9, 0.25, 0.25), 'cinza_claro', pai=raiz, chanfro=0.0)
    caixa((1.4, 0.07, 0.07), (-1.15, 0.25, -0.25), 'cinza_claro', pai=raiz, chanfro=0.0)
    for k in range(3):
        cilindro(0.13, 0.28, (-1.25 - k * 0.32, 0.25, -0.25), 'cinza', 8, rot=(0, math.radians(90), 0), pai=raiz)
    return raiz, prato


def parabolica(loc, esc=1.0, inclina=50, nome='parabolica'):
    """antena parabólica gigante de rastreamento (estação de solo): base, suporte e prato inclinado para o céu (+y).
    Devolve (raiz, prato); o prato é o destaque (cores/escala)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    cilindro(0.9, 0.5, (0, 0, 0.25), 'cinza', 10, pai=raiz)
    caixa((0.7, 0.7, 1.6), (0, 0, 1.3), 'cinza_claro', pai=raiz, chanfro=0.08)
    piv = vazio((0, 0, 2.3), nome + '_piv'); piv.parent = raiz
    piv.rotation_euler = (math.radians(-(90 - inclina)), 0, 0)
    prato = _prato(1.8, 'creme', piv, loc=(0, 0, 0.35), nome=nome + '_prato')
    cilindro(0.04, 1.3, (0, 0, 1.0), 'grafite', 6, pai=piv)
    esfera(0.12, (0, 0, 1.65), 'grafite', pai=piv, sub=1)
    return raiz, prato


# ---------- v7: datacenter (nuvem, servidores, panes) ----------
def servidor(loc, esc=1.0, nome='servidor'):
    """rack de servidor de frente para a câmera (-y): armário grafite, gavetas e uma faixa de luz.
    Devolve (raiz, luz); anime a luz com cores()/piscar() (frio = ok, destaque = carga, alerta = falha)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((1.0, 1.0, 2.4), (0, 0, 1.2), 'grafite', pai=raiz, chanfro=0.06)
    for k in range(6):                                                    # gavetas (as "máquinas" do rack)
        caixa((0.8, 0.04, 0.24), (-0.04, -0.51, 0.45 + k * 0.32), 'cinza', pai=raiz, chanfro=0.02)
    luz = caixa((0.07, 0.04, 1.8), (0.42, -0.52, 1.25), 'frio', nome=f'{nome}_luz', pai=raiz, chanfro=0.0)
    caixa((1.04, 1.04, 0.08), (0, 0, 2.42), 'cinza', pai=raiz, chanfro=0.03)   # tampa
    return raiz, luz


def cenario_datacenter(larg=16, prof=14, alt=6.5, y_fundo=5.5):
    """Sala de servidores: piso elevado de placas, fileiras de racks no fundo e nas laterais,
    calhas de cabos e luminárias no alto; centro livre para a ação."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    t = 2.0
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2), int(t))):      # piso elevado (placas com frestas)
        for j, y in enumerate(range(int(pi), int(pf), int(t))):
            caixa((t - 0.08, t - 0.08, 0.06), (x + t / 2, y + t / 2, -0.03), 'cinza' if (i + j) % 2 else 'fundo', chanfro=0.02)
    caixa((larg, prof, 0.02), (0, (pi + pf) / 2, -0.07), 'grafite', chanfro=0.0)
    caixa((larg, 0.3, alt), (0, pf, alt / 2), 'cinza', chanfro=0.02)
    for sx in (-1, 1):
        caixa((0.3, prof, alt), (sx * larg / 2, (pi + pf) / 2, alt / 2), 'cinza', chanfro=0.02)
    # fileira de racks encostada no fundo
    for k, x in enumerate((-6.6, -5.4, -4.2, 4.2, 5.4, 6.6)):
        caixa((1.1, 1.0, 2.6), (x, pf - 0.8, 1.3), 'grafite', chanfro=0.05)
        for z in range(5):
            esfera(0.045, (x + 0.35, pf - 1.32, 0.6 + z * 0.42), 'frio', sub=1)
    # racks nas laterais (de lado para a câmera)
    for sx in (-1, 1):
        for y in (-3.0, -1.6, -0.2, 1.2, 2.6):
            caixa((1.0, 1.3, 2.6), (sx * (larg / 2 - 0.9), y, 1.3), 'grafite', chanfro=0.05)
            caixa((0.04, 1.0, 0.08), (sx * (larg / 2 - 1.42), y, 2.1), 'frio', chanfro=0.0)
    # calhas de cabos e luminárias
    for x in (-4.0, 0.0, 4.0):
        caixa((0.6, pf + 2.0, 0.12), (x, (pf - 2.0) / 2, alt - 1.0), 'cinza_claro', chanfro=0.02)   # só da metade da sala para o fundo (não cruza a câmera)
    for y in (-3.0, 0.5, 4.0):
        caixa((larg - 1, 0.5, 0.06), (0, y, alt - 0.3), 'creme', chanfro=0.0)
    # porta de vidro com placa no fundo, ao centro
    caixa((2.2, 0.12, 3.2), (0, pf - 0.12, 1.6), 'grafite', chanfro=0.03)
    caixa((1.9, 0.06, 2.9), (0, pf - 0.2, 1.6), 'frio', chanfro=0.0)


# estádio fechado: gramado listrado, arquibancadas com torcida nos 3 lados, cobertura com luzes
def cenario_estadio(larg=22, prof=18, alt=9.5, y_fundo=8):
    """Estádio: gramado em faixas, linhas brancas, arquibancadas com torcida, cobertura e refletores; centro livre."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    meio = (pi + pf) / 2
    # gramado em faixas (duas cores alternadas ao longo de x)
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2), 2)):
        caixa((2, prof, 0.06), (x + 1, meio, -0.03), 'verde2' if i % 2 else 'verde', chanfro=0.0)
    # linhas do campo
    caixa((0.08, prof - 3, 0.02), (-7.5, meio, 0.01), 'creme', chanfro=0.0)
    caixa((15, 0.08, 0.02), (0, pf - 3.2, 0.01), 'creme', chanfro=0.0)
    # placas de publicidade e arquibancadas em degraus (fundo)
    caixa((larg, 0.2, 0.8), (0, pf - 2.9, 0.4), 'grafite', chanfro=0.02)
    sorteio = random.Random(7)
    torcida = ['cinza_claro', 'frio', 'creme', 'grafite', 'cinza']
    for k in range(5):
        y, z = pf - 2.4 + k * 0.6, 0.9 + k * 0.85
        caixa((larg, 0.62, z), (0, y, z / 2), 'cinza' if k % 2 else 'grafite', chanfro=0.0)
        for n in range(26):
            caixa((0.3, 0.26, 0.42), (-larg / 2 + 0.6 + n * 0.82 + sorteio.uniform(-0.1, 0.1), y, z + 0.2),
                  sorteio.choice(torcida), chanfro=0.0)
    # arquibancadas laterais
    for sx in (-1, 1):
        caixa((0.2, prof, 0.8), (sx * (larg / 2 - 2.9), meio, 0.4), 'grafite', chanfro=0.02)
        for k in range(4):
            x, z = sx * (larg / 2 - 2.4 + k * 0.6), 0.9 + k * 0.85
            caixa((0.62, prof, z), (x, meio, z / 2), 'cinza' if k % 2 else 'grafite', chanfro=0.0)
            for n in range(16):
                caixa((0.26, 0.3, 0.42), (x, pi + 0.8 + n * 1.05 + sorteio.uniform(-0.1, 0.1), z + 0.2),
                      sorteio.choice(torcida), chanfro=0.0)
    # paredes e cobertura com barras de luz
    caixa((larg + 2, 0.3, alt), (0, pf + 0.5, alt / 2), 'fundo', chanfro=0.0)
    for sx in (-1, 1):
        caixa((0.3, prof, alt), (sx * (larg / 2 + 0.9), meio, alt / 2), 'fundo', chanfro=0.0)
    caixa((larg + 2, prof + 1, 0.3), (0, meio + 0.5, alt), 'grafite', chanfro=0.0)
    for x in (-6, 0, 6):
        caixa((3.2, 0.3, 0.12), (x, pf - 5, alt - 0.25), 'creme', chanfro=0.0)
        caixa((3.2, 0.3, 0.12), (x, pf - 11, alt - 0.25), 'creme', chanfro=0.0)


# câmera de rastreamento presa por uma haste; a lente é o destaque
def camera_estadio(loc, esc=1.0, nome='camera_estadio'):
    """Câmera de rastreamento pendurada: corpo escuro, haste para cima e lente apontando para -y."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((0.5, 0.8, 0.45), (0, 0, 0), 'grafite', pai=raiz, chanfro=0.06)
    cilindro(0.05, 1.2, (0, 0, 0.8), 'cinza_claro', 8, pai=raiz)
    lente = cilindro(0.17, 0.25, (0, -0.5, 0), 'destaque', 14, rot=(math.radians(90), 0, 0), pai=raiz)
    return raiz, lente


# bola vazada: gomos separados deixam ver o sensor laranja no centro
def bola_sensor(loc, r=1.0, nome='bola_sensor'):
    """Bola de gomos separados com um sensor (núcleo laranja) visível no centro."""
    raiz = vazio(loc, nome)
    n = 42; ouro = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n; h = math.sqrt(1 - z * z); a = i * ouro
        esfera(0.1 * r, (r * h * math.cos(a), r * h * math.sin(a), r * z), 'grafite' if i % 4 == 0 else 'creme', pai=raiz, sub=1)
    for rot in ((0, 0, 0), (math.radians(90), 0, 0), (0, math.radians(90), 0)):   # 3 aros dão o contorno de bola
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.04 * r, major_segments=32, minor_segments=6, rotation=rot)
        _fin(bpy.context.object, 'creme', None, raiz)
    nucleo = esfera(0.42 * r, (0, 0, 0), 'destaque', pai=raiz)
    return raiz, nucleo


# ---------- v7: estrelas e galáxias (supernova) ----------
def galaxia(loc, r=6.0, inclina=60, nome='galaxia', seed=11):
    """galáxia espiral low-poly: núcleo creme achatado e dois braços de pontinhos (creme/cinza_claro/frio).
    inclina = graus de inclinação do disco para a câmera. Devolve (raiz, nucleo); gire a raiz em z (rotation_euler z) para girar."""
    raiz = vazio(loc, nome); raiz.rotation_euler = (math.radians(inclina), 0, 0)
    nucleo = esfera(r * 0.16, (0, 0, 0), 'creme', nome + '_nucleo', raiz, sub=2); nucleo.scale = (1, 1, 0.45)
    random.seed(seed)
    for braco in range(2):
        for i in range(70):
            u = i / 70
            a = braco * math.pi + u * 3.4 * math.pi / 2 + random.uniform(-0.12, 0.12)   # espiral: o ângulo cresce com o raio
            d = r * (0.18 + 0.82 * u) + random.uniform(-0.25, 0.25) * r * 0.1
            cor = 'creme' if random.random() < 0.45 else ('cinza_claro' if random.random() < 0.6 else 'frio')
            esfera(r * random.uniform(0.022, 0.05) * (1.3 - u * 0.6), (math.cos(a) * d, math.sin(a) * d, random.uniform(-0.08, 0.08) * r),
                   cor, pai=raiz, sub=1)
    return raiz, nucleo


def estrela_dupla(loc, esc=1.0, nome='estrela_dupla', n_fluxo=9):
    """par de estrelas: anã branca pequena (creme) com disco de gás em volta e estrela vizinha grande (frio) à direita,
    com uma trilha de gás (destaque_escuro) indo da vizinha para a anã. Devolve (raiz, ana, vizinha, fluxo).
    Para o gás correr, use fluir(fluxo, t0, t1)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    ana = esfera(0.32, (0, 0, 0), 'creme', nome + '_ana', raiz, sub=2)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.62, minor_radius=0.06, major_segments=24, minor_segments=5,
                                     rotation=(math.radians(75), 0, 0))
    disco = _fin(bpy.context.object, 'destaque_escuro', nome + '_disco', raiz)
    viz = esfera(1.25, (2.7, 0.5, 0.15), 'frio', nome + '_vizinha', raiz, sub=2)
    viz.scale = (0.92, 1, 1)   # levemente esticada para o lado da anã (puxada pela gravidade)
    fluxo = []
    for k in range(n_fluxo):
        u = k / (n_fluxo - 1)
        p = (1.55 * (1 - u) + 0.55 * u, 0.35 * (1 - u) - 0.1 * math.sin(u * math.pi), 0.12 * (1 - u) + 0.25 * math.sin(u * math.pi))
        fluxo.append(esfera(0.11 - 0.04 * u, p, 'destaque_escuro', f'{nome}_gas{k}', raiz, sub=1))
    return raiz, ana, viz, fluxo


def fluir(fluxo, t0, t1, passo=0.35):
    """faz a trilha de pontos correr (cada ponto anda até o lugar do seguinte, em ciclo) entre t0 e t1"""
    pos = [tuple(o.location) for o in fluxo]
    for k, o in enumerate(fluxo[:-1]):
        n = int((t1 - t0) / passo)
        for j in range(n + 1):
            o.location = pos[k]; o.keyframe_insert('location', frame=f(t0 + j * passo))
            if j < n:
                o.location = pos[k + 1]; o.keyframe_insert('location', frame=f(t0 + (j + 1) * passo) - 1)


def explosao(loc, r=2.4, nome='explosao', n=18, seed=4):
    """supernova low-poly: bola laranja (nucleo) e cacos ao redor. Nasce invisível (escala 0).
    Use estourar(raiz, t, dur) para a explosão. Devolve (raiz, nucleo, cacos)."""
    raiz = vazio(loc, nome)
    nucleo = esfera(r * 0.55, (0, 0, 0), 'destaque', nome + '_nucleo', raiz, sub=2)
    random.seed(seed); cacos = []
    ouro = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n; h = math.sqrt(1 - z * z); a = i * ouro
        d = r * random.uniform(0.85, 1.1)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=r * 0.09, depth=r * 0.3,
                                        location=(d * h * math.cos(a), d * h * math.sin(a), d * z))
        o = bpy.context.object
        o.rotation_euler = (math.acos(max(-1, min(1, z))), 0, a + math.pi / 2)   # ponta para fora (aprox.)
        cacos.append(_fin(o, 'destaque_escuro' if i % 3 else 'creme', f'{nome}_caco{i}', raiz))
    raiz.scale = (0, 0, 0)
    return raiz, nucleo, cacos


def estourar(raiz, t, dur=0.8, final=1.0):
    """explosão: a raiz da explosao() cresce de 0 a `final` passando de 130% (com som whoosh)"""
    raiz.scale = (0, 0, 0); raiz.keyframe_insert('scale', frame=1); raiz.keyframe_insert('scale', frame=f(t))
    raiz.scale = (final * 1.3,) * 3; raiz.keyframe_insert('scale', frame=f(t + dur * 0.55))
    raiz.scale = (final,) * 3; raiz.keyframe_insert('scale', frame=f(t + dur))
    som(t, 'whoosh')


def processador(loc, esc=1.0, nome='processador'):
    """chip de IA deitado (GPU): placa grafite com pinos nas bordas, núcleo laranja no centro e
    quatro blocos de memória ao lado. Devolve (raiz, nucleo); anime o núcleo com cores()/piscar()."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((2.0, 2.0, 0.12), (0, 0, 0.06), 'verde', pai=raiz, chanfro=0.04)          # placa
    for k in range(7):                                                              # pinos dourados nas bordas
        d = -0.84 + k * 0.28
        for x, y in ((d, -1.04), (d, 1.04), (-1.04, d), (1.04, d)):
            caixa((0.1, 0.1, 0.05), (x, y, 0.06), 'cinza_claro', pai=raiz, chanfro=0.0)
    caixa((1.2, 1.2, 0.14), (0, 0, 0.19), 'grafite', pai=raiz, chanfro=0.04)        # encapsulamento
    nucleo = caixa((0.78, 0.78, 0.06), (0, 0, 0.29), 'destaque', f'{nome}_nucleo', pai=raiz, chanfro=0.02)
    for x, y in ((-0.82, 0.45), (-0.82, -0.45), (0.82, 0.45), (0.82, -0.45)):        # memórias
        caixa((0.26, 0.5, 0.12), (x, y, 0.18), 'cinza', pai=raiz, chanfro=0.02)
    return raiz, nucleo


def missil(loc, esc=1.0, nome='missil'):
    """míssil de cruzeiro deitado, apontando para +x: corpo grafite, ponta laranja, asas curtas e
    cauda. Devolve (raiz, ponta); a ponta é o destaque (mova a raiz para o voo)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    cilindro(0.16, 2.2, (0, 0, 0), 'grafite', 10, rot=(0, math.radians(90), 0), pai=raiz)      # corpo
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.16, radius2=0.0, depth=0.5,
                                    location=(1.35, 0, 0), rotation=(0, math.radians(90), 0))
    ponta = _fin(bpy.context.object, 'destaque', f'{nome}_ponta', raiz)                         # ponta
    caixa((0.45, 1.5, 0.04), (0.05, 0, -0.02), 'cinza', pai=raiz, chanfro=0.02)                # asas
    caixa((0.3, 0.6, 0.04), (-1.0, 0, 0), 'cinza', pai=raiz, chanfro=0.01)                     # cauda horizontal
    caixa((0.3, 0.04, 0.4), (-1.0, 0, 0.2), 'cinza', pai=raiz, chanfro=0.01)                   # cauda vertical
    return raiz, ponta


def quasar(loc, esc=1.0, nome='quasar'):
    """buraco negro com disco de gás laranja girando em volta e dois jatos finos (quasar).
    Devolve (raiz, disco); gire a raiz em z para o disco girar, anime o disco com cores()."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    esfera(0.55, (0, 0, 0), 'grafite', f'{nome}_buraco', raiz, sub=2)                           # o buraco (escuro)
    disco = cilindro(1.7, 0.06, (0, 0, 0), 'destaque', 24, nome=f'{nome}_disco', pai=raiz, chanfro=0.0)
    cilindro(1.05, 0.08, (0, 0, 0), 'creme', 24, pai=raiz, chanfro=0.0)                         # borda interna mais quente
    cilindro(0.62, 0.1, (0, 0, 0), 'grafite', 16, pai=raiz, chanfro=0.0)                        # sombra do buraco
    for s_ in (1, -1):                                                                         # jatos
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.12, radius2=0.02, depth=2.4, location=(0, 0, s_ * 1.5),
                                        rotation=(0 if s_ > 0 else math.radians(180), 0, 0))
        _fin(bpy.context.object, 'cinza_claro', None, raiz)
    return raiz, disco


def caminhao(loc, esc=1.0, nome='caminhao', rot_z=0.0):
    """caminhão baú low-poly, frente para +x: cabine cinza, baú creme, rodas grafite.
    Devolve (raiz, bau); rot_z em graus."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc); raiz.rotation_euler[2] = math.radians(rot_z)
    bau = caixa((2.6, 1.2, 1.3), (-0.4, 0, 1.05), 'creme', f'{nome}_bau', raiz, chanfro=0.06)
    caixa((0.9, 1.15, 1.0), (1.4, 0, 0.9), 'cinza', pai=raiz, chanfro=0.1)                    # cabine
    caixa((0.05, 0.9, 0.4), (1.86, 0, 1.15), 'frio', pai=raiz, chanfro=0.02)                  # para-brisa
    caixa((3.6, 1.0, 0.2), (0.0, 0, 0.35), 'grafite', pai=raiz, chanfro=0.03)                 # chassi
    for x in (-1.3, -0.6, 1.4):
        for y in (-0.6, 0.6):
            cilindro(0.3, 0.22, (x, y, 0.3), 'grafite', 10, rot=(math.radians(90), 0, 0), pai=raiz)
    return raiz, bau


def corte_gramado(loc, esc=1.0, nome='corte_gramado', n_fios=7, seed=2):
    """corte de gramado sintético em camadas (de baixo para cima): cascalho com drenos, manta,
    areia + grânulos de cortiça e fios de plástico verdes. Devolve um dict com as camadas
    {'cascalho', 'drenos', 'manta', 'areia', 'cortica', 'fios'} (listas ou objetos) para animar."""
    import random as _r
    _r.seed(seed)
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    L, P = 3.2, 1.6                                                       # largura e profundidade do bloco
    cam = {}
    cam['cascalho'] = caixa((L, P, 0.7), (0, 0, 0.35), 'cinza', f'{nome}_cascalho', raiz, chanfro=0.03)
    cam['drenos'] = [cilindro(0.12, P + 0.04, (x, 0, 0.3), 'grafite', 8, rot=(math.radians(90), 0, 0),
                              nome=f'{nome}_dreno{k}', pai=raiz, chanfro=0.0) for k, x in enumerate((-1.0, 0.0, 1.0))]
    cam['manta'] = caixa((L, P, 0.12), (0, 0, 0.76), 'frio', f'{nome}_manta', raiz, chanfro=0.02)
    cam['areia'] = caixa((L, P, 0.22), (0, 0, 0.93), 'creme', f'{nome}_areia', raiz, chanfro=0.02)
    cam['cortica'] = [esfera(0.06, (_r.uniform(-L / 2 + 0.1, L / 2 - 0.1), _r.uniform(-P / 2 + 0.1, P / 2 - 0.1), 1.08),
                             'pele', f'{nome}_cort{k}', raiz, sub=1) for k in range(40)]
    cam['fios'] = []
    for i in range(n_fios * 2):
        for j in range(4):
            x = -L / 2 + 0.12 + i * (L - 0.24) / (n_fios * 2 - 1); y = -P / 2 + 0.15 + j * (P - 0.3) / 3
            cam['fios'].append(caixa((0.05, 0.05, 0.55), (x + _r.uniform(-0.03, 0.03), y, 1.3), 'verde2',
                                     f'{nome}_fio{i}_{j}', raiz, chanfro=0.0))
    return raiz, cam


# ---------- v7: rede elétrica em campo aberto (apagão, energia) ----------
def cenario_campo(tam=220, seed=7):
    """ABERTO: campo low-poly até o horizonte, morros baixos ao longe e poucas árvores nas bordas.
    Use quando o tema é a própria paisagem de infraestrutura (rede elétrica, linhas de transmissão).
    O miolo (raio ~9 m em volta da origem) fica plano e livre para a maquete da cena."""
    bpy.context.scene.world.color = COR['fundo']
    random.seed(seed)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60, size=tam, location=(0, 0, 0))
    o = bpy.context.object
    for v in o.data.vertices:                     # plano no centro, ondulado só longe (low-poly)
        d = math.hypot(v.co.x, v.co.y - 4)
        v.co.z = 0 if d < 12 else random.uniform(-0.1, 0.35) * min((d - 12) / 8, 3)
    for p in o.data.polygons:
        p.use_smooth = False
    _fin(o, 'verde', 'campo')
    for x, y, e in ((-45, 70, 9.0), (-15, 85, 6.0), (25, 78, 8.0), (60, 90, 7.0)):   # morros no horizonte
        esfera(e, (x, y, -e * 0.55), 'verde2', sub=1).scale = (1.8, 1.0, 0.6)
    for _ in range(26):                           # poucas árvores, longe da ação e fora da frente da câmera
        a = random.uniform(0.15 * math.pi, 0.85 * math.pi); d = random.uniform(14, 34)
        arvore((math.cos(a) * d, math.sin(a) * d + 2), random.uniform(1.0, 1.6))


def torre_linha(loc, esc=1.0, nome='torre'):
    """torre de transmissão: mastro afinando, duas travessas e isoladores nas pontas.
    Os pontos de cabo ficam em (x ± 0.75*esc, y, 2.75*esc). Devolve a raiz."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    cone(0.22, 0.07, 3.0, (0, 0, 1.5), 'cinza_claro', 4, pai=raiz)
    for z, l in ((2.85, 1.7), (2.3, 1.2)):
        caixa((l, 0.08, 0.08), (0, 0, z), 'cinza_claro', pai=raiz, chanfro=0.01)
    for x in (-0.75, 0.75):
        cilindro(0.05, 0.22, (x, 0, 2.75), 'creme', 6, pai=raiz)
    return raiz


def subestacao(loc, esc=1.0, nome='subestacao'):
    """subestação compacta: cerca baixa, dois transformadores com isoladores, pórtico e um disjuntor.
    Devolve (raiz, disjuntor): anime o disjuntor (cores/piscar; laranja = desarmou/corte de carga)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((3.4, 2.4, 0.06), (0, 0, 0.03), 'cinza', pai=raiz, chanfro=0.0)                    # piso de brita
    for x in (-1.7, -0.85, 0, 0.85, 1.7):                                                     # cerca: postes...
        for y in (-1.2, 1.2):
            caixa((0.06, 0.06, 0.7), (x, y, 0.35), 'cinza_claro', pai=raiz, chanfro=0.0)
    for y in (-1.2, 1.2):                                                                     # ...e trilhos
        caixa((3.4, 0.03, 0.04), (0, y, 0.62), 'cinza_claro', pai=raiz, chanfro=0.0)
    for x in (-1.7, 1.7):
        caixa((0.03, 2.4, 0.04), (x, 0, 0.62), 'cinza_claro', pai=raiz, chanfro=0.0)
    for x in (-0.8, 0.4):                                                                     # transformadores
        caixa((0.8, 0.7, 0.8), (x, 0.35, 0.45), 'grafite', pai=raiz, chanfro=0.05)
        for k in range(3):
            caixa((0.04, 0.72, 0.6), (x - 0.25 + k * 0.25, 0.35, 0.45), 'cinza', pai=raiz, chanfro=0.0)   # aletas
            cone(0.07, 0.03, 0.35, (x - 0.22 + k * 0.22, 0.35, 1.02), 'creme', 6, pai=raiz)              # isoladores
    for x in (-1.3, 1.3):                                                                     # pórtico de entrada
        caixa((0.1, 0.1, 1.9), (x, 0.9, 0.95), 'cinza_claro', pai=raiz, chanfro=0.0)
    caixa((2.7, 0.1, 0.1), (0, 0.9, 1.9), 'cinza_claro', pai=raiz, chanfro=0.0)
    disj = caixa((0.42, 0.42, 0.55), (1.2, -0.5, 0.33), 'cinza_claro', nome=f'{nome}_disjuntor', pai=raiz, chanfro=0.05)
    return raiz, disj


def casa(loc, esc=1.0, nome='casa'):
    """casinha de bairro: bloco, telhado de duas águas e janela na frente (-y).
    Devolve (raiz, janela): a janela acende/apaga (cores: creme/destaque_escuro = luz, grafite = apagada)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((0.7, 0.6, 0.5), (0, 0, 0.25), 'cinza', pai=raiz, chanfro=0.03)
    for s in (-1, 1):                                                                         # duas águas
        t = caixa((0.78, 0.4, 0.06), (0, s * 0.15, 0.6), 'grafite', pai=raiz, chanfro=0.01)
        t.rotation_euler = (math.radians(-s * 35), 0, 0)
    jan = caixa((0.22, 0.02, 0.18), (0, -0.31, 0.28), 'creme', nome=f'{nome}_janela', pai=raiz, chanfro=0.0)
    return raiz, jan


def usina(loc, esc=1.0, nome='usina'):
    """usina geradora genérica (sem fumaça): galpão, duas chaminés baixas, gerador redondo e luz de status.
    Devolve (raiz, luz): anime a luz (frio = gerando; alerta/piscar = falha)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((1.8, 1.2, 1.1), (0, 0.2, 0.55), 'grafite', pai=raiz, chanfro=0.06)
    caixa((1.9, 1.3, 0.1), (0, 0.2, 1.12), 'cinza', pai=raiz, chanfro=0.02)
    for x in (-0.5, 0.2):
        cilindro(0.18, 1.0, (x, 0.45, 1.6), 'cinza', 10, pai=raiz)
    cilindro(0.38, 0.5, (0.55, -0.45, 0.45), 'cinza_claro', 12, rot=(math.radians(90), 0, 0), pai=raiz)   # gerador
    luz = esfera(0.12, (-0.55, -0.42, 0.85), 'frio', nome=f'{nome}_luz', pai=raiz, sub=1)
    return raiz, luz


# ---------- v8: quarto, calendário e ampulheta (tempo, rotina, fim de ano) ----------
def cenario_quarto(larg=16, prof=14, alt=6.0, y_fundo=5.5):
    """Quarto escuro fechado: piso de tábuas, janela de noite na parede do fundo, cama à esquerda,
    escrivaninha com luminária à direita, quadro na parede. Centro livre; nenhum laranja no cenário."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2))):            # piso de tábuas alternadas
        caixa((0.97, prof, 0.06), (x + 0.5, (pi + pf) / 2, -0.03), ('fundo', 'grafite')[i % 2], chanfro=0.02)
    caixa((larg, 0.3, alt), (0, pf, alt / 2), 'cinza', chanfro=0.02)          # parede do fundo
    caixa((larg, 0.34, 0.3), (0, pf - 0.03, 0.15), 'grafite', chanfro=0.03)  # rodapé
    for sx in (-1, 1):
        caixa((0.3, prof, alt), (sx * larg / 2, (pi + pf) / 2, alt / 2), 'cinza', chanfro=0.02)
    caixa((larg, prof, 0.2), (0, (pi + pf) / 2, alt), 'grafite', chanfro=0.0)  # teto
    # janela de noite (vidro azul-escuro, moldura e cruz)
    caixa((3.0, 0.14, 2.2), (0, pf - 0.18, 3.4), 'grafite', chanfro=0.04)
    caixa((2.7, 0.02, 1.9), (0, pf - 0.26, 3.4), 'frio', chanfro=0.0)
    caixa((0.08, 0.04, 1.9), (0, pf - 0.28, 3.4), 'grafite', chanfro=0.0)
    caixa((2.7, 0.04, 0.08), (0, pf - 0.28, 3.4), 'grafite', chanfro=0.0)
    esfera(0.22, (0.75, pf - 0.3, 3.95), 'creme', sub=2)                        # lua na janela
    # cama à esquerda, de lado
    bx = -larg / 2 + 1.6
    caixa((2.4, 4.2, 0.5), (bx, 1.6, 0.3), 'grafite', chanfro=0.06)
    caixa((2.3, 4.0, 0.3), (bx, 1.6, 0.68), 'cinza_claro', chanfro=0.12)
    caixa((2.4, 0.25, 1.4), (bx, 3.8, 0.7), 'grafite', chanfro=0.05)
    caixa((1.6, 0.6, 0.25), (bx, 3.2, 0.95), 'creme', chanfro=0.1)
    caixa((2.34, 2.2, 0.08), (bx, 0.6, 0.86), 'frio', chanfro=0.03)          # coberta
    # escrivaninha à direita com luminária
    dx = larg / 2 - 1.5
    caixa((1.6, 3.0, 0.08), (dx, 2.2, 1.0), 'cinza_claro', chanfro=0.02)
    for yy in (0.9, 3.5):
        caixa((1.4, 0.08, 1.0), (dx, yy, 0.5), 'grafite', chanfro=0.02)
    cilindro(0.18, 0.05, (dx, 3.0, 1.06), 'grafite', 10)
    cilindro(0.03, 0.7, (dx, 3.0, 1.4), 'grafite', 6)
    cone(0.25, 0.08, 0.3, (dx, 2.85, 1.75), 'creme', 10, rot=(math.radians(-30), 0, 0))
    caixa((1.2, 0.06, 1.5), (-4.0, pf - 0.18, 3.3), 'grafite', chanfro=0.02)   # quadro na parede
    caixa((1.0, 0.02, 1.3), (-4.0, pf - 0.22, 3.3), 'cinza_claro', chanfro=0.0)


MESES = ['JAN', 'FEV', 'MAR', 'ABR', 'MAI', 'JUN', 'JUL', 'AGO', 'SET', 'OUT', 'NOV', 'DEZ']


def calendario(loc, esc=1.0, ano='2026', nome='calendario'):
    """calendário de pé num cavalete, com 12 folhas (JAN na frente, DEZ atrás, em laranja).
    Devolve (raiz, folhas): folhas[0] = JAN ... folhas[11] = DEZ; use arrancar_folha(folha, t)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    for sx in (-1, 1):                                                   # pés do cavalete
        caixa((0.12, 0.12, 3.2), (sx * 0.9, 0.35, 1.5), 'grafite', pai=raiz, chanfro=0.03).rotation_euler = (math.radians(-8), 0, 0)
    caixa((2.4, 0.12, 2.6), (0, 0.12, 1.9), 'grafite', pai=raiz, chanfro=0.04)   # placa de trás
    caixa((2.4, 0.14, 0.5), (0, 0.0, 3.35), 'cinza', pai=raiz, chanfro=0.05)     # cabeçalho
    t = placa(ano, (0, -0.1, 3.35), tam=0.3, pai=raiz)
    for k in range(6):                                                   # argolas
        cilindro(0.06, 0.25, (-0.9 + k * 0.36, -0.05, 3.05), 'cinza_claro', 8, rot=(math.radians(90), 0, 0), pai=raiz)
    folhas = []
    for i, m in enumerate(MESES):
        y = -0.03 - (11 - i) * 0.04                                     # JAN na frente (y menor)
        piv = vazio((0, y, 3.05), f'{nome}_f{i}'); piv.parent = raiz       # pivô no topo: a folha gira para cima
        caixa((2.2, 0.02, 2.2), (0, 0, -1.12), 'destaque' if i == 11 else 'creme', pai=piv, chanfro=0.0)
        bpy.ops.object.text_add(location=(0, -0.012, -0.75), rotation=(math.radians(90), 0, 0))
        o = bpy.context.object; o.data.body = m; o.data.size = 0.62; o.data.extrude = 0.003
        o.data.align_x = 'CENTER'; o.data.align_y = 'CENTER'
        o.data.materials.append(mat(COR['grafite'])); o.parent = piv
        for r_ in range(3):                                              # grade de dias (risquinhos)
            for c_ in range(5):
                caixa((0.22, 0.01, 0.14), (-0.76 + c_ * 0.38, -0.012, -1.35 - r_ * 0.3), 'cinza_claro' if i < 11 else 'destaque_escuro', pai=piv, chanfro=0.0)
        folhas.append(piv)
    return raiz, folhas


def arrancar_folha(folha, t, dur=0.3):
    """a folha do calendário vira para cima e some (passou o mês)"""
    folha.keyframe_insert('rotation_euler', frame=f(t))
    folha.rotation_euler = (math.radians(-170), 0, 0); folha.keyframe_insert('rotation_euler', frame=f(t + dur))
    sumir(folha, t + dur, 0.05)


def ampulheta(loc, esc=1.0, nome='ampulheta'):
    """ampulheta estilizada (sem vidro): tampas, 3 colunas, gargalo e a areia laranja (funil em cima, monte embaixo).
    Devolve (raiz, cima, baixo): anime cima.scale (1 -> 0) e baixo.scale (0 -> 1); vire a raiz no eixo y."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    for z in (0.08, 2.32):
        cilindro(0.75, 0.16, (0, 0, z), 'grafite', 12, pai=raiz)
    for k in range(3):
        a = math.radians(90 + k * 120)
        cilindro(0.06, 2.2, (0.62 * math.cos(a), 0.62 * math.sin(a), 1.2), 'cinza', 8, pai=raiz)
    cilindro(0.08, 0.12, (0, 0, 1.2), 'frio', 8, pai=raiz)                  # gargalo (sem vidro opaco: a areia fica visível)
    pc = vazio((0, 0, 1.25), nome + '_cima'); pc.parent = raiz            # pivô no gargalo
    cone(0.04, 0.46, 0.8, (0, 0, 0.45), 'destaque', 12, pai=pc).name = nome + '_areia_cima'
    pb = vazio((0, 0, 0.17), nome + '_baixo'); pb.parent = raiz            # pivô no fundo
    cone(0.44, 0.04, 0.55, (0, -0.06, 0.28), 'destaque', 12, pai=pb).name = nome + '_areia_baixo'
    pb.scale = (1, 1, 0.001)
    return raiz, pc, pb


# ---------- v9: armazenamento e renováveis (baterias, solar, eólica) ----------
def bateria(loc, esc=1.0, nome='bateria'):
    """bateria gigante de rede (BESS): contêiner com portas, ventiladores no teto e um medidor de carga na frente (-y).
    Devolve (raiz, carga): carga cresce em scale z a partir da base (0.05 = vazia, 1 = cheia); cor destaque = o miolo da cena."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((2.4, 1.0, 1.05), (0, 0, 0.6), 'cinza', pai=raiz, chanfro=0.05)              # contêiner
    caixa((2.5, 1.1, 0.1), (0, 0, 0.05), 'grafite', pai=raiz, chanfro=0.02)            # base
    for x in (-0.85, 0.85):                                                            # portas
        caixa((0.5, 0.03, 0.85), (x, -0.51, 0.6), 'grafite', pai=raiz, chanfro=0.01)
    for x in (-0.6, 0.0, 0.6):                                                         # ventiladores no teto
        cilindro(0.17, 0.08, (x, 0.1, 1.16), 'grafite', 10, pai=raiz)
    caixa((0.62, 0.03, 0.82), (0, -0.51, 0.6), 'grafite', pai=raiz, chanfro=0.01)      # moldura do medidor
    caixa((0.5, 0.02, 0.7), (0, -0.53, 0.6), 'fundo', pai=raiz, chanfro=0.0)
    base = vazio((0, -0.545, 0.25), nome + '_base'); base.parent = raiz
    caixa((0.44, 0.02, 0.66), (0, 0, 0.33), 'destaque', nome=nome + '_carga', pai=base, chanfro=0.0)
    cilindro(0.06, 0.12, (0, -0.02, 1.08), 'creme', 8, pai=raiz)                       # polo/raio de energia no topo do medidor
    base.scale = (1, 1, 0.05)
    return raiz, base


def painel_solar(loc, esc=1.0, nome='painel'):
    """painel solar inclinado num suporte, virado para -y (para a câmera). Devolve (raiz, vidro): o vidro pode mudar de cor (frio = gerando)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    for x in (-0.45, 0.45):
        caixa((0.06, 0.06, 0.7), (x, 0.2, 0.35), 'grafite', pai=raiz, chanfro=0.01)
    vidro = caixa((1.3, 0.8, 0.05), (0, 0, 0.6), 'frio', nome=nome + '_vidro', pai=raiz, chanfro=0.02)
    vidro.rotation_euler = (math.radians(30), 0, 0)      # +30° = face para -y (câmera), borda de trás mais alta
    for k in (-0.22, 0.22):                                                            # divisões das células
        l = caixa((0.02, 0.8, 0.06), (k, 0, 0.6), 'cinza', pai=raiz, chanfro=0.0); l.rotation_euler = vidro.rotation_euler
    return raiz, vidro


def turbina_eolica(loc, esc=1.0, nome='turbina'):
    """aerogerador: torre cônica, nacele e rotor de 3 pás virado para -y. Devolve (raiz, rotor): gire rotor.rotation_euler y."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    cone(0.14, 0.07, 3.0, (0, 0, 1.5), 'creme', 10, pai=raiz)
    caixa((0.24, 0.55, 0.22), (0, 0.05, 3.05), 'creme', pai=raiz, chanfro=0.05)
    rotor = vazio((0, -0.26, 3.05), nome + '_rotor'); rotor.parent = raiz
    esfera(0.1, (0, -0.02, 0), 'cinza_claro', pai=rotor, sub=1)
    for k in range(3):
        a = math.radians(90 + k * 120)
        p = caixa((0.12, 0.03, 1.3), (math.cos(a) * 0.68, 0, math.sin(a) * 0.68), 'creme', pai=rotor, chanfro=0.01)
        p.rotation_euler = (0, -a + math.radians(90), 0)
    return raiz, rotor


def girar(o, t0, t1, voltas=1.0, eixo=1):
    """gira um objeto em volta de um eixo (0=x, 1=y, 2=z) entre t0 e t1, em velocidade constante (rotor, roda)."""
    ed = bpy.context.preferences.edit; antes = ed.keyframe_new_interpolation_type
    ed.keyframe_new_interpolation_type = 'LINEAR'                                      # chaves novas sem aceleração/freio
    r0 = list(o.rotation_euler); o.keyframe_insert('rotation_euler', frame=f(t0))
    r1 = list(r0); r1[eixo] += voltas * 2 * math.pi; o.rotation_euler = r1; o.keyframe_insert('rotation_euler', frame=f(t1))
    ed.keyframe_new_interpolation_type = antes


def sol(loc, r=0.7, nome='sol'):
    """sol low-poly com coroa de raios curtos (meio-dia, energia solar). Devolve a raiz (mova para fazer o arco do dia)."""
    raiz = vazio(loc, nome)
    esfera(r, (0, 0, 0), 'creme', pai=raiz, sub=1)
    for k in range(8):
        a = math.radians(k * 45)
        c = caixa((0.1, 0.1, r * 0.5), (math.cos(a) * r * 1.45, 0, math.sin(a) * r * 1.45), 'creme', pai=raiz, chanfro=0.0)
        c.rotation_euler = (0, -a + math.radians(90), 0)
    return raiz


# ---------- v9: escritório (trabalho, feriado, CLT, empresas) ----------
def mesa_trabalho(loc, esc=1.0, nome='mesa'):
    """mesa de escritório com monitor e cadeira vazia (cadeira do lado -y, de frente para o fundo).
    Devolve (raiz, tela): a tela acende/apaga (grafite = desligada, frio = ligada, destaque = em foco)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((1.8, 0.9, 0.08), (0, 0, 0.95), 'cinza_claro', pai=raiz, chanfro=0.02)        # tampo
    for sx in (-1, 1):
        caixa((0.08, 0.8, 0.92), (sx * 0.82, 0, 0.46), 'grafite', pai=raiz, chanfro=0.02)
    caixa((0.9, 0.08, 0.6), (0, 0.2, 1.4), 'grafite', pai=raiz, chanfro=0.03)           # monitor
    tela = caixa((0.8, 0.02, 0.5), (0, 0.15, 1.41), 'grafite', nome=f'{nome}_tela', pai=raiz, chanfro=0.0)
    cilindro(0.05, 0.2, (0, 0.25, 1.05), 'grafite', 8, pai=raiz)
    caixa((0.6, 0.6, 0.08), (0, -0.85, 0.5), 'grafite', pai=raiz, chanfro=0.04)          # cadeira
    caixa((0.6, 0.08, 0.7), (0, -1.12, 0.9), 'grafite', pai=raiz, chanfro=0.04)
    cilindro(0.05, 0.46, (0, -0.85, 0.24), 'cinza', 6, pai=raiz)
    return raiz, tela


def cenario_escritorio(larg=16, prof=14, alt=6.0, y_fundo=5.5):
    """Escritório fechado e vazio: carpete em placas, parede do fundo com duas janelas de dia e relógio,
    quadro de avisos, baias com monitores desligados nas laterais, bebedouro, luminárias. Centro livre."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    t = 2.0
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2), int(t))):               # carpete em placas
        for j, y in enumerate(range(int(pi), int(pf), int(t))):
            caixa((t - 0.03, t - 0.03, 0.06), (x + t / 2, y + t / 2, -0.03), ('fundo', 'grafite')[(i + j) % 2], chanfro=0.01)
    caixa((larg, 0.3, alt), (0, pf, alt / 2), 'cinza', chanfro=0.02)                    # parede do fundo
    caixa((larg, 0.34, 0.3), (0, pf - 0.03, 0.15), 'grafite', chanfro=0.03)
    for sx in (-1, 1):
        caixa((0.3, prof, alt), (sx * larg / 2, (pi + pf) / 2, alt / 2), 'cinza', chanfro=0.02)
    caixa((larg, prof, 0.2), (0, (pi + pf) / 2, alt), 'grafite', chanfro=0.0)            # teto
    for jx in (-4.2, 4.2):                                                              # janelas de dia
        caixa((3.0, 0.14, 2.0), (jx, pf - 0.18, 3.3), 'grafite', chanfro=0.04)
        caixa((2.8, 0.02, 1.8), (jx, pf - 0.26, 3.3), 'frio', chanfro=0.0)
        for k in (-0.7, 0.0, 0.7):
            caixa((0.06, 0.04, 1.8), (jx + k, pf - 0.28, 3.3), 'grafite', chanfro=0.0)
    cilindro(0.42, 0.08, (0, pf - 0.2, 4.4), 'creme', 16, rot=(math.radians(90), 0, 0))  # relógio
    caixa((0.05, 0.02, 0.3), (0, pf - 0.26, 4.5), 'grafite', chanfro=0.0)
    caixa((0.22, 0.02, 0.05), (0.09, pf - 0.26, 4.4), 'grafite', chanfro=0.0)
    caixa((2.0, 0.06, 1.3), (0, pf - 0.18, 2.7), 'cinza_claro', chanfro=0.02)            # quadro de avisos
    for k, (dx, dz, cor) in enumerate([(-0.5, 0.25, 'creme'), (0.2, 0.3, 'creme'), (0.55, -0.2, 'creme'), (-0.3, -0.3, 'frio')]):
        caixa((0.45, 0.02, 0.4), (dx, pf - 0.22, 2.7 + dz), cor, chanfro=0.0)
    for sx in (-1, 1):                                                                  # baias laterais
        x = sx * (larg / 2 - 1.4)
        for y in (pf - 1.6, pf - 4.0):
            m, _ = mesa_trabalho((x, y, 0), esc=1.0, nome=f'baia_{sx}_{int(y)}')
            m.rotation_euler = (0, 0, math.radians(-90 * sx))
        caixa((0.08, 5.0, 1.4), (x - sx * 1.0, pf - 2.8, 0.7), 'grafite', chanfro=0.02)   # divisória
    bx = larg / 2 - 0.6                                                                  # bebedouro
    caixa((0.5, 0.5, 1.0), (bx, pf - 6.2, 0.5), 'cinza_claro', chanfro=0.04)
    cilindro(0.2, 0.5, (bx, pf - 6.2, 1.25), 'frio', 12)
    for lx in (-4, 0, 4):                                                                # luminárias
        caixa((2.4, 0.5, 0.1), (lx, 0, alt - 0.4), 'creme', chanfro=0.03)
        cilindro(0.03, 0.4, (lx, 0, alt - 0.2), 'grafite', 6)


def cenario_plenario(larg=18, prof=15, alt=7.0, y_fundo=6.0):
    """Plenário fechado (Câmara/Senado): carpete em placas, bancadas em arco nas duas laterais viradas
    para a mesa diretora no fundo (elevada), painel de votação com grade de luzes e brasão redondo,
    luminárias em fileira no teto. Corredor central livre para maquete."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    t = 1.0                                                                             # placas de 1 m: a base do quadro nunca fica lisa
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2))):                       # carpete em placas
        for j, y in enumerate(range(int(pi), int(pf))):
            caixa((t - 0.03, t - 0.03, 0.06), (x + t / 2, y + t / 2, -0.03), ('fundo', 'grafite')[(i + j) % 2], chanfro=0.01)
    caixa((larg, 0.3, alt), (0, pf, alt / 2), 'cinza', chanfro=0.02)                    # parede do fundo
    for sx in (-1, 1):
        caixa((0.3, prof, alt), (sx * larg / 2, (pi + pf) / 2, alt / 2), 'cinza', chanfro=0.02)
        for k in range(5):                                                              # ripas verticais nas laterais
            caixa((0.12, 0.25, alt - 0.6), (sx * (larg / 2 - 0.2), pf - 1.5 - k * 2.4, alt / 2), 'grafite', chanfro=0.02)
    caixa((larg, prof, 0.2), (0, (pi + pf) / 2, alt), 'grafite', chanfro=0.0)            # teto
    # mesa diretora: tablado de dois degraus e bancada longa
    caixa((8.0, 2.2, 0.35), (0, pf - 1.4, 0.175), 'grafite', chanfro=0.03)
    caixa((6.4, 1.4, 0.35), (0, pf - 1.1, 0.525), 'cinza', chanfro=0.03)
    caixa((5.6, 0.7, 0.9), (0, pf - 1.5, 1.15), 'cinza_claro', chanfro=0.05)
    for k in range(5):                                                                  # cadeiras da mesa
        caixa((0.5, 0.12, 0.9), (-2.0 + k, pf - 0.9, 1.45), 'grafite', chanfro=0.04)
    # painel de votação: moldura, grade de luzinhas (nomes/votos) e brasão no meio
    caixa((10.0, 0.14, 2.6), (0, pf - 0.2, 4.4), 'grafite', chanfro=0.05)
    for col in range(16):
        for lin in range(5):
            if 6 <= col <= 9:
                continue
            x = -4.5 + col * 0.6; z = 3.5 + lin * 0.45
            caixa((0.42, 0.03, 0.12), (x, pf - 0.29, z), ('creme', 'frio', 'cinza_claro')[(col * 3 + lin) % 3], chanfro=0.0)
    cilindro(0.95, 0.08, (0, pf - 0.3, 4.4), 'cinza_claro', 20, rot=(math.radians(90), 0, 0))   # brasão
    cilindro(0.65, 0.1, (0, pf - 0.33, 4.4), 'creme', 20, rot=(math.radians(90), 0, 0))
    # bancadas em arco nas laterais, viradas para a mesa (centro do arco = mesa)
    cx, cy = 0.0, pf - 1.4
    for fila, R in enumerate((6.0, 7.4, 8.8)):
        z0 = fila * 0.25
        for lado in (-1, 1):
            for k in range(4):
                a = math.radians(-90 + lado * (32 + k * 13))
                x, y = cx + R * math.cos(a), cy + R * math.sin(a)
                if abs(x) > larg / 2 - 0.8 or y < pi + 0.8:
                    continue
                g = math.atan2(cy - y, cx - x) - math.pi / 2                         # mesa virada para o centro
                if fila:
                    caixa((1.5, 1.2, z0), (x, y, z0 / 2), 'cinza', chanfro=0.02).rotation_euler = (0, 0, g)
                caixa((1.3, 0.45, 0.75), (x, y, z0 + 0.375), 'cinza_claro', chanfro=0.04).rotation_euler = (0, 0, g)
                caixa((0.32, 0.04, 0.22), (x, y, z0 + 0.86), 'frio', chanfro=0.0).rotation_euler = (0.3, 0, g)
    for ly in (pf - 3.0, pf - 7.0, pf - 11.0):                                         # luminárias
        for lx in (-4.5, 0, 4.5):
            caixa((2.4, 0.5, 0.1), (lx, ly, alt - 0.4), 'creme', chanfro=0.03)
            cilindro(0.03, 0.4, (lx, ly, alt - 0.2), 'grafite', 6)


def tornado(loc, esc=1.0, nome='tornado'):
    """funil de tornado: nuvem-mãe escura em cima, anéis que afinam até o chão e poeira girando na base.
    Devolve (raiz, funil): gire o funil com girar(funil, t0, t1, voltas, eixo=2); a raiz anda pelo cenário."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    for dx, dy, r in ((-1.0, 0.2, 0.9), (0.0, 0.0, 1.2), (1.0, 0.25, 0.85), (0.4, 0.6, 0.8)):   # nuvem-mãe
        esfera(r, (dx, dy, 4.6), 'grafite', pai=raiz, sub=1)
    funil = vazio((0, 0, 0), nome + '_funil'); funil.parent = raiz
    n = 8
    for k in range(n):                                       # anéis: largos em cima, finos embaixo, levemente tortos
        z = 0.35 + k * 0.5; r = 0.18 + (k / (n - 1)) ** 1.6 * 1.05
        c = cilindro(r, 0.42, (math.sin(k * 0.9) * 0.12, 0, z), 'cinza_claro' if k % 2 else 'cinza', 9, pai=funil, chanfro=0.05)
        c.rotation_euler = (0, 0, k * 0.35)
    random.seed(13)
    for k in range(10):                                      # poeira e galhos girando na base
        a = k * 2 * math.pi / 10; d = random.uniform(0.55, 0.9)
        caixa((0.16, 0.08, 0.08), (math.cos(a) * d, math.sin(a) * d, random.uniform(0.15, 0.6)),
              'cinza' if k % 3 else 'destaque_escuro', pai=funil, chanfro=0.0).rotation_euler = (0.4, 0.3, a)
    return raiz, funil


def arvore_solta(loc, esc=1.0, nome='arv', tipo='copa'):
    """árvore com raiz própria (pivô na base), para cair: tombar(arv, t, direção_em_graus).
    Diferente de arvore(), que é só cenário e não anima."""
    raiz = vazio((loc[0], loc[1], 0), nome); raiz.scale = (esc, esc, esc)
    cilindro(0.12, 1.0, (0, 0, 0.5), 'tronco', 6, pai=raiz)
    if tipo == 'pinho':
        for i, rr in enumerate((0.7, 0.52, 0.36)):
            cone(rr, 0, 0.75, (0, 0, 1.05 + i * 0.42), 'folha', 7, pai=raiz)
    else:
        esfera(0.62, (0, 0, 1.35), random.choice(['folha', 'folha2']), pai=raiz, sub=1)
    return raiz


def tombar(arv, t, direcao=0.0, dur=0.4, angulo=84):
    """derruba uma arvore_solta no instante t para o lado `direcao` (graus no plano do chão; 0 = +x)."""
    a = math.radians(direcao)
    arv.rotation_mode = 'YXZ'                               # inclina no y primeiro, depois vira no z
    arv.keyframe_insert('rotation_euler', frame=f(t))
    arv.rotation_euler = (0, 0, a)                          # vira para a direção...
    arv.rotation_euler[1] = math.radians(angulo)            # ...e deita em volta do eixo y local
    arv.keyframe_insert('rotation_euler', frame=f(t + dur))


def cenario_floresta(livre=(-5.0, 5.0, -8.0, 4.5), seed=17, n=520, raio=60):
    """ABERTO: mata fechada até o horizonte (floresta, parque nacional, tornado, queimada, desmatamento).
    Chão ondulado longe, morros cobertos de mata no fundo e nuvens escuras de tempestade no céu.
    `livre` = (x0, x1, y0, y1): retângulo sem árvores de cenário, para as peças animadas da cena."""
    bpy.context.scene.world.color = COR['fundo']
    random.seed(seed)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60, size=raio * 4, location=(0, 0, 0))
    o = bpy.context.object
    for v in o.data.vertices:                     # plano perto da ação, ondulado longe (low-poly)
        d = math.hypot(v.co.x, v.co.y - 4)
        v.co.z = 0 if d < 14 else random.uniform(-0.1, 0.5) * min((d - 14) / 8, 3)
    for p in o.data.polygons:
        p.use_smooth = False
    _fin(o, 'verde', 'chao_mata')
    for x, y, e in ((-50, 75, 10.0), (-18, 90, 7.0), (22, 80, 9.0), (58, 92, 8.0)):   # morros no horizonte
        esfera(e, (x, y, -e * 0.5), 'verde2', sub=1).scale = (1.8, 1.0, 0.6)
    x0, x1, y0, y1 = livre
    feitas = 0
    while feitas < n:                             # mata densa: árvores pequenas (escala de maquete) até longe
        x = random.uniform(-raio, raio); y = random.uniform(y0 - 2, raio)
        if x0 - 0.4 < x < x1 + 0.4 and y0 < y < y1 + 0.4:
            continue                              # deixa o miolo livre para a cena
        d = math.hypot(x, y)
        arvore((x, y), random.uniform(0.45, 0.6) * (1 + max(0, d - 15) / 30))
        feitas += 1
    for _ in range(18):                           # céu de tempestade: nuvens escuras espalhadas (o topo do quadro nunca fica liso)
        nuvem((random.uniform(-45, 45), random.uniform(16, 60), random.uniform(6.5, 12)), esc=random.uniform(2.2, 4.2), cor='grafite')


# ---------- v10: cidade alta e prédio em corte (construção) · escudo genérico (futebol) ----------
def cenario_cidade(seed=22):
    """ABERTO: quarteirões, mar no horizonte e torres altas com janelas ao fundo; centro (|x| < 5, y < 5) livre."""
    bpy.context.scene.world.color = COR['fundo']
    rnd = random.Random(seed)
    for i in range(-12, 12):                                   # calçada em placas: o chão nunca fica liso
        for j in range(-9, 8):
            caixa((1.94, 1.94, 0.06), (i * 2 + 1, j * 2 + 1, -0.03), ('cinza', 'fundo')[(i + j) % 2], chanfro=0.0)
    caixa((240, 240, 0.1), (0, 0, -0.2), 'grafite', chanfro=0.0)
    caixa((240, 60, 0.1), (0, 90, -0.1), 'frio', chanfro=0.0)   # mar ao longe
    for y, n, passo, zmin, zmax in ((9, 5, 5.2, 7, 11), (16, 7, 5.0, 12, 19), (25, 9, 5.6, 17, 27)):
        for k in range(n):
            x = (k - (n - 1) / 2) * passo; h = rnd.uniform(zmin, zmax); w = rnd.uniform(3.2, 4.2)
            caixa((w, 3, h), (x, y, h / 2), rnd.choice(['cinza', 'grafite', 'fundo']), chanfro=0.04)
            for a in range(int(h / 1.3)):                       # fileiras de janelas
                for b in (-1, 0, 1):
                    caixa((w * 0.2, 0.06, 0.6), (x + b * w * 0.29, y - 1.52, 0.9 + a * 1.3),
                          rnd.choice(['frio', 'frio', 'fundo', 'cinza_claro']), chanfro=0.0)
    for x, y, z, e in ((-9, 34, 25, 3.5), (6, 34, 29, 4), (0, 36, 20, 3)):
        nuvem((x, y, z), e, 'cinza')


def piscina(loc, esc=1.0, nome='piscina'):
    """piscina em corte (frente aberta: dá para ver a água). Devolve (raiz, agua); a água tem o pivô no fundo:
    anime agua.scale z (0.02 = vazia, 1 = cheia)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((5.0, 2.4, 0.16), (0, 0, 0.08), 'creme', pai=raiz)
    for sx in (-1, 1):
        caixa((0.16, 2.4, 1.3), (sx * 2.42, 0, 0.65), 'creme', pai=raiz)
    caixa((5.0, 0.16, 1.3), (0, 1.12, 0.65), 'creme', pai=raiz)
    caixa((5.0, 0.16, 0.3), (0, -1.12, 0.15), 'creme', pai=raiz)
    agua = vazio((0, 0, 0.16), nome + '_agua'); agua.parent = raiz
    caixa((4.66, 2.1, 1.0), (0, 0, 0.5), 'frio', pai=agua, chanfro=0.0)
    for k in range(4):                                          # marolas na superfície
        caixa((0.7, 0.07, 0.03), (-1.6 + k * 1.05, -0.5 + (k % 2) * 0.8, 1.01), 'cinza_claro', pai=agua, chanfro=0.0)
    return raiz, agua


def predio_corte(loc, andares=8, pe=0.9, nome='predio'):
    """esqueleto de prédio: lajes, 4 pilares na frente e 4 atrás, sapatas. Devolve (raiz, pilares_da_frente, altura)."""
    raiz = vazio(loc, nome); alt = andares * pe; frente = []
    for k in range(1, andares + 1):
        caixa((5.6, 3.0, 0.14), (0, 0, k * pe - 0.07), 'cinza_claro', pai=raiz, chanfro=0.02)
        caixa((5.0, 0.06, pe - 0.2), (0, 1.2, k * pe - pe / 2), 'grafite' if k % 2 else 'fundo', pai=raiz, chanfro=0.0)
    for x in (-2.4, -0.8, 0.8, 2.4):
        for y in (-1.3, 1.3):
            o = cilindro(0.15, alt, (x, y, alt / 2), 'creme', 8, pai=raiz, nome=f'{nome}_pilar', chanfro=0.0)
            if y < 0:
                frente.append(o)
        caixa((0.8, 0.8, 0.3), (x, -1.3, 0.15), 'cinza', pai=raiz)
    return raiz, frente, alt


def escudo(loc, esc=1.0, cor='destaque', nome='escudo'):
    """escudo de futebol GENÉRICO (sem clube real): corpo com ponta embaixo e faixa clara"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    pts = [(-0.5, 0.55), (0.5, 0.55), (0.5, -0.05), (0.3, -0.4), (0, -0.65), (-0.3, -0.4), (-0.5, -0.05)]
    n = len(pts); d = 0.07
    me = bpy.data.meshes.new(nome)
    me.from_pydata([(x, -d, z) for x, z in pts] + [(x, d, z) for x, z in pts], [],
                   [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)])
    o = bpy.data.objects.new(nome + '_corpo', me); bpy.context.collection.objects.link(o)
    _fin(o, cor, pai=raiz)
    caixa((0.9, 0.04, 0.18), (0, -0.09, 0.2), 'creme', pai=raiz, chanfro=0.0)
    return raiz


# ---------- v14: prêmios (troféu genérico) ----------
def trofeu(loc, esc=1.0, cor='destaque', nome='trofeu'):
    """troféu GENÉRICO (taça de duas alças sobre base em degraus), sem imitar estatueta real.
    Devolve (raiz, taca): taca é o corpo colorido (use trocar_cor/piscar para destacar)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((0.9, 0.9, 0.22), (0, 0, 0.11), 'grafite', pai=raiz, chanfro=0.03)            # base
    caixa((0.66, 0.66, 0.2), (0, 0, 0.32), 'cinza', pai=raiz, chanfro=0.03)             # degrau
    caixa((0.5, 0.03, 0.1), (0, -0.345, 0.32), 'creme', pai=raiz, chanfro=0.0)          # plaquinha
    cilindro(0.08, 0.42, (0, 0, 0.63), cor, 8, pai=raiz)                                # haste
    cone(0.26, 0.08, 0.14, (0, 0, 0.88), cor, 12, pai=raiz)                             # pescoço
    taca = cone(0.22, 0.52, 0.72, (0, 0, 1.31), cor, 12, nome=nome + '_taca', pai=raiz)  # taça
    for s in (-1, 1):                                                                  # alças
        cilindro(0.05, 0.42, (s * 0.58, 0, 1.36), cor, 6, pai=raiz)
        caixa((0.18, 0.08, 0.08), (s * 0.5, 0, 1.6), cor, pai=raiz, chanfro=0.01)
        caixa((0.3, 0.08, 0.08), (s * 0.42, 0, 1.15), cor, pai=raiz, chanfro=0.01)
    cilindro(0.5, 0.06, (0, 0, 1.69), cor, 12, pai=raiz)                                # borda
    return raiz, taca


# ---------- v15: tênis de mesa (ginásio, mesa, raquete) ----------
def cenario_ginasio(larg=16, prof=14, alt=7.0, y_fundo=5.5):
    """Ginásio coberto de tênis de mesa: piso de quadra em placas, área de jogo frio cercada por
    barreiras baixas, arquibancada com torcida no fundo, placar e refletores no teto. Centro livre."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    t = 2.0
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2), int(t))):                # piso em placas
        for j, y in enumerate(range(int(pi), int(pf), int(t))):
            caixa((t - 0.03, t - 0.03, 0.06), (x + t / 2, y + t / 2, -0.03), ('fundo', 'grafite')[(i + j) % 2], chanfro=0.01)
    for dx, dy, w, h in ((0, -3.5, 9.0, 0.08), (0, 3.2, 9.0, 0.08), (-4.5, -0.15, 0.08, 6.7), (4.5, -0.15, 0.08, 6.7)):
        caixa((w, h, 0.02), (dx, dy, 0.01), 'creme', chanfro=0.0)                       # linhas da área de jogo
    for k in range(-3, 4):                                                               # faixas do piso de quadra
        caixa((0.04, 6.7, 0.015), (k * 1.2, -0.15, 0.008), 'cinza', chanfro=0.0)
    sorteio = random.Random(15)
    for x in [-4.6 + k * 1.15 for k in range(9)]:                                       # barreiras baixas (fundo)
        caixa((1.1, 0.12, 0.7), (x, 3.4, 0.35), ('grafite', 'destaque_escuro')[int(x * 10) % 2 == 0], chanfro=0.02)
    for sx in (-1, 1):                                                                  # barreiras laterais
        for y in [-2.8 + k * 1.15 for k in range(6)]:
            caixa((0.12, 1.1, 0.7), (sx * 4.6, y, 0.35), 'grafite', chanfro=0.02)
    torcida = ['cinza_claro', 'frio', 'creme', 'grafite', 'cinza', 'pele']
    for k in range(5):                                                                  # arquibancada no fundo
        y, z = pf - 1.6 + k * 0.0, 0.0
        y, z = 4.2 + k * 0.5, 0.6 + k * 0.7
        caixa((larg, 0.52, z), (0, y, z / 2), 'cinza' if k % 2 else 'grafite', chanfro=0.0)
        for n in range(22):
            caixa((0.3, 0.26, 0.42), (-larg / 2 + 0.7 + n * 0.7 + sorteio.uniform(-0.1, 0.1), y, z + 0.2),
                  sorteio.choice(torcida), chanfro=0.0)
    caixa((larg, 0.3, alt), (0, pf + 1.0, alt / 2), 'cinza', chanfro=0.02)               # parede do fundo
    for sx in (-1, 1):
        caixa((0.3, prof + 2, alt), (sx * larg / 2, (pi + pf) / 2 + 1, alt / 2), 'cinza', chanfro=0.02)
    caixa((larg, prof + 2, 0.2), (0, (pi + pf) / 2 + 1, alt), 'grafite', chanfro=0.0)    # teto
    caixa((3.6, 0.2, 1.3), (0, pf + 0.8, 5.3), 'grafite', chanfro=0.04)                  # placar
    for dx in (-0.9, 0.9):
        caixa((1.2, 0.04, 0.8), (dx, pf + 0.68, 5.3), 'frio', chanfro=0.0)
    for lx in (-4, 0, 4):                                                                # refletores
        for ly in (-2.0, 2.0):
            caixa((1.6, 0.5, 0.12), (lx, ly, alt - 0.5), 'creme', chanfro=0.03)
            cilindro(0.03, 0.4, (lx, ly, alt - 0.25), 'grafite', 6)


def mesa_pingue(loc, esc=1.0, nome='mesa_pingue'):
    """mesa de tênis de mesa (2,74 x 1,525 m, altura 0,76) com linhas claras e rede; comprimento em x.
    Devolve (raiz, rede)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((2.74, 1.525, 0.05), (0, 0, 0.735), 'frio', pai=raiz, chanfro=0.01)            # tampo
    for dy in (-0.74, 0.74):                                                             # bordas laterais
        caixa((2.74, 0.02, 0.006), (0, dy, 0.762), 'creme', pai=raiz, chanfro=0.0)
    for dx in (-1.36, 1.36):                                                             # linhas de fundo
        caixa((0.02, 1.525, 0.006), (dx, 0, 0.762), 'creme', pai=raiz, chanfro=0.0)
    caixa((2.74, 0.01, 0.006), (0, 0, 0.762), 'creme', pai=raiz, chanfro=0.0)            # linha central
    for dx in (-1.1, 1.1):                                                               # pés
        caixa((0.12, 1.2, 0.08), (dx, 0, 0.12), 'grafite', pai=raiz, chanfro=0.01)
        caixa((0.1, 0.1, 0.6), (dx, 0, 0.42), 'grafite', pai=raiz, chanfro=0.01)
    rede = caixa((0.02, 1.83, 0.1525), (0, 0, 0.84), 'grafite', nome=nome + '_rede', pai=raiz, chanfro=0.0)
    caixa((0.03, 1.83, 0.02), (0, 0, 0.92), 'creme', pai=raiz, chanfro=0.0)              # fita branca da rede
    for dy in (-0.915, 0.915):
        cilindro(0.015, 0.18, (0, dy, 0.85), 'cinza_claro', 6, pai=raiz)
    return raiz, rede


def raquete(loc, esc=1.0, nome='raquete'):
    """raquete de tênis de mesa em pé (lâmina de frente para -y): borrachas grafite e alerta, cabo creme.
    Devolve (raiz, lamina)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    lamina = cilindro(0.085, 0.012, (0, 0, 0.2), 'alerta', 16, rot=(math.radians(90), 0, 0), nome=nome + '_lamina', pai=raiz)
    lamina.scale = (1.0, 1.1, 1.0)
    cilindro(0.085, 0.006, (0, 0.009, 0.2), 'grafite', 16, rot=(math.radians(90), 0, 0), pai=raiz)
    caixa((0.035, 0.03, 0.11), (0, 0, 0.06), 'creme', pai=raiz, chanfro=0.01)            # cabo
    return raiz, lamina


# ---------- v15: captura de movimentos (The Witcher 4, Lady Gaga) ----------
# Pose em T (braços abertos) compartilhada pelo ator, pelo esqueleto e pelo monstro: o mesmo "esqueleto"
# veste corpos diferentes. Coordenadas para altura ~1,7 (esc=1); y negativo = para a câmera.
POSE_T = {
    'cabeca': (0, 0, 1.62), 'pescoco': (0, 0, 1.42), 'peito': (0, 0, 1.18), 'quadril': (0, 0, 0.9),
    'ombro_e': (-0.27, 0, 1.36), 'ombro_d': (0.27, 0, 1.36), 'cotovelo_e': (-0.62, 0, 1.36), 'cotovelo_d': (0.62, 0, 1.36),
    'mao_e': (-0.95, 0, 1.36), 'mao_d': (0.95, 0, 1.36), 'anca_e': (-0.14, 0, 0.86), 'anca_d': (0.14, 0, 0.86),
    'joelho_e': (-0.16, 0, 0.48), 'joelho_d': (0.16, 0, 0.48), 'pe_e': (-0.18, 0, 0.07), 'pe_d': (0.18, 0, 0.07),
}
OSSOS_T = [('cabeca', 'pescoco'), ('pescoco', 'peito'), ('peito', 'quadril'), ('pescoco', 'ombro_e'), ('pescoco', 'ombro_d'),
           ('ombro_e', 'cotovelo_e'), ('cotovelo_e', 'mao_e'), ('ombro_d', 'cotovelo_d'), ('cotovelo_d', 'mao_d'),
           ('quadril', 'anca_e'), ('quadril', 'anca_d'), ('anca_e', 'joelho_e'), ('joelho_e', 'pe_e'), ('anca_d', 'joelho_d'), ('joelho_d', 'pe_d')]


def osso(p1, p2, r, cor, pai=None, nome=None, lados=8):
    """cilindro ligando dois pontos (osso, viga, linha de visão). Devolve o objeto."""
    dx, dy, dz = (p2[i] - p1[i] for i in range(3))
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    meio = tuple((p1[i] + p2[i]) / 2 for i in range(3))
    o = cilindro(r, L, meio, cor, lados, pai=pai, nome=nome, chanfro=0.0)
    o.rotation_euler = (0, math.acos(max(-1, min(1, dz / L))), math.atan2(dy, dx))   # alinha o eixo z do cilindro com p1->p2
    return o


def ator_mocap(loc, esc=1.0, nome='ator'):
    """Ator de captura de movimentos em pose T: macacão escuro, touca, bolinhas creme (marcadores) nas juntas.
    Devolve (raiz, corpo, marcadores): `corpo` = lista das peças do macacão (some com sumir e só as bolinhas ficam),
    `marcadores` = lista de bolinhas (acenda com cores(m, [(t, 'destaque')]))."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc); J = POSE_T; corpo = []
    corpo.append(cilindro(0.24, 0.62, (0, 0, 1.12), 'grafite', 10, pai=raiz))                  # tronco
    corpo.append(cilindro(0.2, 0.2, (0, 0, 0.86), 'grafite', 10, pai=raiz))                    # quadril
    corpo.append(esfera(0.17, J['cabeca'], 'grafite', pai=raiz))                               # touca
    corpo.append(caixa((0.22, 0.05, 0.14), (0, -0.15, 1.6), 'pele', pai=raiz, chanfro=0.02))  # rosto
    for a, b in (('ombro_e', 'mao_e'), ('ombro_d', 'mao_d'), ('anca_e', 'pe_e'), ('anca_d', 'pe_d')):
        corpo.append(osso(J[a], J[b], 0.075 if 'ombro' in a else 0.09, 'grafite', pai=raiz))
    for lado in ('e', 'd'):
        corpo.append(esfera(0.08, J['mao_' + lado], 'cinza', pai=raiz, sub=1))                   # luvas
        x = J['pe_' + lado][0]
        corpo.append(caixa((0.14, 0.3, 0.1), (x, -0.06, 0.05), 'cinza', pai=raiz, chanfro=0.03))   # tênis
    marcadores = []
    frente = {'cabeca': -0.17, 'pescoco': -0.12, 'peito': -0.25, 'quadril': -0.21}
    extras = [((-0.12, 0, 1.3), -0.24), ((0.12, 0, 1.3), -0.24), ((-0.13, 0, 1.0), -0.24), ((0.13, 0, 1.0), -0.24),
              ((-0.44, 0, 1.36), -0.08), ((0.44, 0, 1.36), -0.08), ((-0.79, 0, 1.36), -0.08), ((0.79, 0, 1.36), -0.08),
              ((-0.15, 0, 0.67), -0.1), ((0.15, 0, 0.67), -0.1), ((-0.17, 0, 0.27), -0.1), ((0.17, 0, 0.27), -0.1),
              ((-0.1, 0, 1.72), -0.13), ((0.1, 0, 1.72), -0.13)]
    pontos = [((p[0], p[1], p[2]), frente.get(k, -0.1)) for k, p in J.items()] + extras
    for i, (p, dy) in enumerate(pontos):
        marcadores.append(esfera(0.045, (p[0], dy, p[2]), 'creme', pai=raiz, nome=f'{nome}_m{i}', sub=1))
    return raiz, corpo, marcadores


def esqueleto(loc, esc=1.0, nome='esqueleto'):
    """Esqueleto digital em pose T (o que o computador monta ligando os marcadores): ossos creme finos e juntas laranja.
    Mesmas posições do ator_mocap. Devolve (raiz, ossos, juntas)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc); J = POSE_T
    ossos = [osso(J[a], J[b], 0.025, 'creme', pai=raiz) for a, b in OSSOS_T]
    juntas = [esfera(0.05, p, 'destaque', pai=raiz, sub=1) for p in J.values()]
    return raiz, ossos, juntas


def monstro(loc, esc=1.0, nome='monstro'):
    """Criatura genérica em pose T (mesmo esqueleto do ator): corpo largo e curvado, chifres, garras e olhos acesos.
    Não imita nenhum personagem real. Devolve raiz."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc); J = POSE_T
    caixa((0.7, 0.45, 0.62), (0, 0.02, 1.16), 'verde', pai=raiz, chanfro=0.15)                 # tronco largo
    caixa((0.5, 0.36, 0.3), (0, 0, 0.84), 'grafite', pai=raiz, chanfro=0.1)
    esfera(0.2, (0, -0.04, 1.6), 'verde2', pai=raiz, sub=1)                                    # cabeça
    for sx in (-1, 1):
        cone(0.06, 0.0, 0.32, (sx * 0.14, -0.02, 1.86), 'creme', 6, rot=(0, math.radians(-sx * 25), 0), pai=raiz)   # chifres
        esfera(0.035, (sx * 0.07, -0.21, 1.63), 'alerta', pai=raiz, sub=1)                     # olhos
    for a, b in (('ombro_e', 'mao_e'), ('ombro_d', 'mao_d')):
        osso(J[a], J[b], 0.12, 'verde', pai=raiz)
        x = J[b][0]; sx = 1 if x > 0 else -1
        for k in range(3):                                                                     # garras
            cone(0.03, 0.0, 0.2, (x + sx * 0.12, -0.05 + k * 0.05, 1.32 - k * 0.04), 'creme', 5, rot=(0, math.radians(sx * 90), 0), pai=raiz)
    for a, b in (('anca_e', 'pe_e'), ('anca_d', 'pe_d')):
        osso(J[a], J[b], 0.13, 'verde', pai=raiz)
        caixa((0.24, 0.34, 0.12), (J[b][0], -0.06, 0.06), 'grafite', pai=raiz, chanfro=0.04)
    for k in range(4):                                                                         # espinhos nas costas
        cone(0.07, 0.0, 0.22, (0, 0.27, 1.0 + k * 0.16), 'grafite', 5, rot=(math.radians(-70), 0, 0), pai=raiz)
    return raiz


def camera_mocap(loc, mira, esc=1.0, nome='cam_mocap'):
    """Câmera infravermelha de captura apontada para `mira`: corpo grafite e anel de LEDs (acenda com cores).
    Devolve (raiz, anel)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    dx, dy, dz = (mira[i] - loc[i] for i in range(3)); d = math.sqrt(dx * dx + dy * dy + dz * dz)
    raiz.rotation_euler = (-math.asin(dz / d) if d else 0, 0, math.atan2(dx, -dy))   # a lente (-y local) olha para a mira
    caixa((0.34, 0.42, 0.3), (0, 0, 0), 'grafite', pai=raiz, chanfro=0.05)
    anel = cilindro(0.15, 0.06, (0, -0.23, 0), 'cinza', 14, rot=(math.radians(90), 0, 0), pai=raiz, nome=nome + '_anel')
    cilindro(0.08, 0.08, (0, -0.25, 0), 'grafite', 12, rot=(math.radians(90), 0, 0), pai=raiz)
    return raiz, anel


def cenario_estudio_mocap(larg=16, prof=14, alt=6.5, y_fundo=5.5, volume=6.0):
    """Estúdio de captura de movimentos: sala escura, piso em placas com a área de captura marcada com fita creme,
    treliça em volta da área no alto (onde ficam as câmeras: use camera_mocap nos pontos de TRELICA_MOCAP),
    mesa de operação com monitores no fundo. Centro livre para o ator."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    for i, x in enumerate(range(int(-larg / 2), int(larg / 2))):
        for j, y in enumerate(range(int(pi), int(pf))):
            caixa((0.97, 0.97, 0.06), (x + 0.5, y + 0.5, -0.03), ('fundo', 'cinza')[(i + j) % 2], chanfro=0.02)
    h = volume / 2
    for (a, b) in (((-h, -h), (h, -h)), ((-h, h), (h, h)), ((-h, -h), (-h, h)), ((h, -h), (h, h))):   # fita da área de captura
        osso((a[0], a[1], 0.02), (b[0], b[1], 0.02), 0.04, 'creme', lados=4)
    caixa((0.6, 0.06, 0.02), (0, 0, 0.02), 'creme', chanfro=0.0); caixa((0.06, 0.6, 0.02), (0, 0, 0.02), 'creme', chanfro=0.0)   # cruz do centro
    parede = COR['grafite']
    caixa((larg, 0.3, alt), (0, pf, alt / 2), parede, chanfro=0.02)
    for sx in (-1, 1):
        caixa((0.3, prof, alt), (sx * larg / 2, (pi + pf) / 2, alt / 2), parede, chanfro=0.02)
    # painéis acústicos na parede do fundo
    for k in range(-3, 4):
        for z in (1.6, 3.2, 4.8):
            caixa((1.9, 0.12, 1.4), (k * 2.2, pf - 0.2, z), 'cinza' if (k + int(z)) % 2 else 'fundo', chanfro=0.06)
    # treliça: 4 postes e um quadro de vigas no alto, em volta da área de captura
    th = alt - 1.2; tr = h + 1.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            caixa((0.16, 0.16, th), (sx * tr, sy * tr + 1.0, th / 2), 'cinza_claro', chanfro=0.03)
    for (a, b) in (((-tr, -tr), (tr, -tr)), ((-tr, tr), (tr, tr)), ((-tr, -tr), (-tr, tr)), ((tr, -tr), (tr, tr))):
        osso((a[0], a[1] + 1.0, th), (b[0], b[1] + 1.0, th), 0.09, 'cinza_claro', lados=6)
    # mesa de operação com monitores (fundo à direita)
    mx, my = 5.6, pf - 1.4
    caixa((3.0, 1.0, 0.9), (mx, my, 0.45), 'cinza', chanfro=0.05)
    for k, dx in enumerate((-0.8, 0.6)):
        caixa((1.2, 0.08, 0.75), (mx + dx, my + 0.25, 1.4), 'grafite', chanfro=0.03)
        caixa((1.06, 0.02, 0.6), (mx + dx, my + 0.2, 1.4), 'frio', chanfro=0.0)
    caixa((larg, prof, 0.2), (0, (pi + pf) / 2, alt), 'grafite', chanfro=0.0)
    # teto com grade de vigas e luminárias (o topo do quadro nunca fica liso)
    for k in range(int(pi), int(pf) + 1, 2):
        caixa((larg, 0.25, 0.3), (0, k, alt - 0.25), 'cinza', chanfro=0.03)
    for x in range(int(-larg / 2) + 2, int(larg / 2) - 1, 2):
        caixa((0.2, prof, 0.2), (x, (pi + pf) / 2, alt - 0.45), 'cinza_claro', chanfro=0.03)
    for lx in (-5, -1, 3):
        for ly in (-5, -1, 3):
            caixa((1.4, 0.5, 0.1), (lx + 1, ly, alt - 0.6), 'creme', chanfro=0.03)


def trelica_mocap(volume=6.0, alt=6.5, n=12):
    """pontos (x, y, z) na treliça do cenario_estudio_mocap para pôr n câmeras (distribuídas em volta)."""
    th = alt - 1.2 - 0.3; tr = volume / 2 + 1.2; pts = []
    lados = [((-tr, -tr), (tr, -tr)), ((tr, -tr), (tr, tr)), ((tr, tr), (-tr, tr)), ((-tr, tr), (-tr, -tr))]
    por = n // 4
    for (a, b) in lados:
        for k in range(por):
            u = (k + 0.5) / por
            pts.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + 1.0, th))
    return pts


# ---------- v: superlua (Lua e órbita) ----------
def lua(loc, r=1.0, nome='lua', seed=9):
    """Lua low-poly: esfera cinza_claro com manchas escuras (mares) e crateras rasas.
    Devolve (raiz, corpo); anime o brilho com cores(corpo, [(t, 'creme')]) e o tamanho pela raiz."""
    raiz = vazio(loc, nome)
    corpo = esfera(r, (0, 0, 0), 'cinza_claro', nome + '_corpo', raiz, sub=3)
    random.seed(seed)
    for k in range(16):
        a = random.uniform(0, 2 * math.pi); b = random.uniform(-1.1, 1.1)
        d = r * 0.955                                                  # disco quase todo enterrado: só a mancha escura aparece
        p = (math.cos(a) * math.cos(b) * d, math.sin(a) * math.cos(b) * d, math.sin(b) * d)
        cilindro(r * random.uniform(0.12, 0.26), r * 0.05, p, 'cinza', lados=9,
                 rot=(0, math.pi / 2 - b, a), pai=raiz)              # gira o disco para ficar deitado na superfície
    return raiz, corpo


def ponto_orbita(centro, a, b, ang):
    """ponto da órbita oval no plano vertical x-z (de frente para a câmera).
    ang=0 é o ponto mais perto (em cima, do lado do foco onde fica a Terra); ang=pi é o mais longe (embaixo)."""
    return (centro[0] + b * math.sin(ang), centro[1], centro[2] + a * math.cos(ang))


def orbita(centro, a=4.0, b=3.2, n=40, cor='cinza_claro', nome='orbita'):
    """órbita oval tracejada (pontinhos) no plano x-z. a = meio eixo vertical, b = meio eixo horizontal.
    A Terra vai no foco: (centro x, centro y, centro z + sqrt(a²-b²)). Devolve (raiz, pontos); surja os pontos em sequência."""
    raiz = vazio(centro, nome)
    pts = []
    for k in range(n):
        x, y, z = ponto_orbita((0, 0, 0), a, b, 2 * math.pi * k / n)
        pts.append(esfera(0.1, (x, y, z), cor, pai=raiz, sub=1))
    return raiz, pts


def percorrer(o, centro, a, b, t0, t1, ang0, ang1, passo=0.15):
    """leva o objeto pela órbita oval de ang0 até ang1 (radianos) entre t0 e t1, em velocidade constante."""
    n = max(2, int((t1 - t0) / passo))
    for k in range(n + 1):
        u = k / n
        o.location = ponto_orbita(centro, a, b, ang0 + (ang1 - ang0) * u)
        o.keyframe_insert('location', frame=f(t0 + (t1 - t0) * u))


# ---------- v12: cinema (sala, pipoca e ingresso) ----------
def poltrona(loc, nome='poltrona'):
    """poltrona de cinema virada para a tela (+y)"""
    raiz = vazio(loc, nome)
    caixa((0.72, 0.6, 0.35), (0, 0, 0.28), 'grafite', pai=raiz, chanfro=0.05)
    caixa((0.72, 0.18, 0.95), (0, -0.32, 0.62), 'frio', pai=raiz, chanfro=0.06)
    for sx in (-1, 1):
        caixa((0.09, 0.6, 0.5), (sx * 0.4, 0, 0.38), 'cinza_claro', pai=raiz, chanfro=0.02)
    return raiz


def cenario_cinema(larg=16, prof=15, alt=7.0, y_fundo=5.5):
    """Sala de cinema: tela grande no fundo, cortinas, poltronas em dois blocos e corredor central livre.
    Devolve (tela, lugares): lugares = posições (x, y, z) dos assentos, para sentar pessoas."""
    bpy.context.scene.world.color = COR['fundo']
    pi, pf = y_fundo - prof, y_fundo
    ym = (pi + pf) / 2
    for i in range(int(larg)):                                                          # carpete em placas
        for j in range(int(prof)):
            caixa((0.97, 0.97, 0.06), (-larg / 2 + 0.5 + i, pi + 0.5 + j, -0.03), ('cinza', 'grafite')[(i + j) % 2], chanfro=0.01)
    caixa((larg, 0.3, alt), (0, pf + 0.2, alt / 2), 'grafite', chanfro=0.02)            # parede da tela
    caixa((9.4, 0.12, 4.5), (0, pf - 0.02, 3.5), 'cinza_claro', chanfro=0.03)           # moldura
    tela = caixa((9.0, 0.1, 4.1), (0, pf - 0.1, 3.5), 'frio', nome='tela', chanfro=0.02)
    for sx in (-1, 1):
        for k in range(6):                                                              # cortina em gomos
            cilindro(0.26, alt - 0.6, (sx * (5.1 + k * 0.46), pf - 0.2, alt / 2), ('destaque_escuro', 'cinza')[k % 2], 8)
        caixa((0.3, prof, alt), (sx * larg / 2, ym, alt / 2), 'cinza', chanfro=0.02)
        for k in range(7):                                                              # painéis acústicos e arandelas
            caixa((0.12, 1.5, 3.4), (sx * (larg / 2 - 0.2), pi + 1.2 + k * 2.0, 3.4), ('grafite', 'fundo')[k % 2], chanfro=0.04)
            caixa((0.16, 0.3, 0.5), (sx * (larg / 2 - 0.35), pi + 2.2 + k * 2.0, 3.6), 'creme', chanfro=0.04)
    caixa((larg, prof, 0.2), (0, ym, alt), 'grafite', chanfro=0.0)                      # teto com vigas e luminárias
    for k in range(8):
        caixa((larg, 0.22, 0.3), (0, pi + 1 + k * 1.9, alt - 0.25), 'cinza', chanfro=0.02)
        for lx in (-4.5, -1.5, 1.5, 4.5):
            caixa((0.7, 0.4, 0.1), (lx, pi + 1.9 + k * 1.9, alt - 0.18), 'creme', chanfro=0.02)
    lugares = []
    for j in range(6):                                                                  # dois blocos de poltronas
        for sx in (-1, 1):
            for k in range(5):
                p = (sx * (2.9 + k * 0.95), -5.0 + j * 1.45, 0.0)
                poltrona(p); lugares.append(p)
        for sx in (-1, 1):
            caixa((0.12, 0.3, 0.06), (sx * 2.25, -5.0 + j * 1.45, 0.02), 'destaque', chanfro=0.01)   # luz do corredor
    return tela, lugares


def balde_pipoca(loc, esc=1.0, nome='balde_pipoca', seed=3):
    """balde de pipoca listrado; devolve (raiz, pipocas)"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    cone(0.62, 0.92, 1.7, (0, 0, 0.85), 'creme', 24, pai=raiz)
    inc = math.atan(0.30 / 1.7)
    for k in range(8):                                                                  # listras laranja acompanhando a inclinação
        a = 2 * math.pi * k / 8 + math.pi / 8
        o = caixa((0.3, 0.05, 1.68), (0.785 * math.cos(a), 0.785 * math.sin(a), 0.85), 'destaque', pai=raiz, chanfro=0.01)
        o.rotation_euler = (inc, 0, a + math.pi / 2)
    cilindro(0.95, 0.08, (0, 0, 1.7), 'destaque_escuro', 24, pai=raiz)
    rnd = random.Random(seed); pipocas = []
    for k in range(95):
        a, d = rnd.uniform(0, 2 * math.pi), 0.82 * math.sqrt(rnd.random())
        p = esfera(rnd.uniform(0.11, 0.17), (d * math.cos(a), d * math.sin(a), 1.78 + 0.5 * (1 - d) + rnd.uniform(-0.05, 0.1)),
                   'creme' if k % 4 else 'pele', pai=raiz, sub=1)
        pipocas.append(p)
    return raiz, pipocas


def ingresso(loc, partes=((0.43, 'destaque'), (0.45, 'creme'), (0.12, 'cinza_claro')), larg=4.0, alt=1.8, nome='ingresso'):
    """ingresso em pé, de frente para -y, já cortado em fatias proporcionais [(fração, cor)];
    devolve (raiz, fatias): mova cada fatia para mostrar a divisão do dinheiro"""
    raiz = vazio(loc, nome); fatias = []; x = -larg / 2
    for i, (fr, cor) in enumerate(partes):
        w = larg * fr
        g = vazio((x + w / 2, 0, alt / 2), f'{nome}_{i}'); g.parent = raiz
        caixa((w - 0.02, 0.14, alt), (0, 0, 0), cor, pai=g, chanfro=0.03)
        for dz in (-1, 1):                                                              # faixa escura em cima e embaixo
            caixa((w - 0.02, 0.03, 0.12), (0, -0.075, dz * (alt / 2 - 0.22)), 'grafite', pai=g, chanfro=0.0)
        if i:                                                                           # picote
            for k in range(6):
                caixa((0.05, 0.03, 0.14), (-w / 2 + 0.06, -0.08, -alt / 2 + 0.4 + k * 0.2), 'grafite', pai=g, chanfro=0.0)
        fatias.append(g); x += w
    return raiz, fatias


# ---------- v15: montanha, musaranho, crânio, microscópio, armadilha e árvore de parentesco (espécie nova) ----------
def juntar(objs, nome):
    """junta vários objetos num só (mesma aparência; o render fica bem mais rápido com poucos objetos)"""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = nome
    return objs[0]


def copia(molde, loc, esc=(1, 1, 1), rot=(0, 0, 0), propria=False):
    """cópia barata de um objeto (compartilha a malha, como uma referência); propria=True copia a malha, para poder juntar()"""
    o = bpy.data.objects.new(molde.name, molde.data.copy() if propria else molde.data)
    o.location, o.scale, o.rotation_euler = loc, esc, rot
    bpy.context.collection.objects.link(o); return o


def cenario_montanha(livre=(-14.0, 14.0, -9.0, 3.5), seed=31, n=230):
    """ABERTO: clareira de montanha com mata de pinheiros, picos com neve no horizonte e nuvens claras.
    `livre` = (x0, x1, y0, y1): retângulo sem árvores, com capim e pedrinhas, para as peças da cena."""
    bpy.context.scene.world.color = COR['frio']
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=230, y_subdivisions=230, size=150, location=(0, 40, 0))
    o = bpy.context.object
    for v in o.data.vertices:                                  # plano na clareira, ondulado na mata
        d = max(0, v.co.y + 40 - 8)
        v.co.z = rnd.uniform(-0.1, 0.5) * min(d / 8, 3)
    _fin(o, 'verde', 'chao_montanha')
    o.display.show_shadows = False                             # o chão recebe sombra, mas não projeta (render mais rápido)
    o.data.materials.append(mat(COR['verde2'])); o.data.materials.append(mat(COR['cinza']))
    for p in o.data.polygons:                                  # facetas em 2 tons (e um pouco de pedra): o chão nunca fica liso
        p.use_smooth = False
        p.material_index = rnd.choice((0, 0, 0, 1, 1, 1, 2))
    for x, y, h in ((-42, 92, 34), (-20, 100, 44), (4, 96, 36), (27, 104, 47), (50, 94, 35), (-64, 98, 38), (72, 100, 40)):
        cone(h * 0.62, 0, h, (x, y, h / 2 - 2), 'cinza', 7)    # pico
        cone(h * 0.212, 0, h * 0.34, (x, y, h * 0.83 - 1.9), 'creme', 7)   # neve no topo
    x0, x1, y0, y1 = livre; feitas = 0
    antes = set(bpy.data.objects); arvore((0, 0), 1.0, tipo='pinho')   # 1 pinheiro-molde, o resto é cópia (render rápido)
    pinho = juntar([o for o in bpy.data.objects if o not in antes], 'pinho')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    while feitas < n:                                          # pinheiros até longe
        x, y = rnd.uniform(-45, 45), rnd.uniform(y0, 62)
        if x0 < x < x1 and y0 <= y < y1:
            continue
        copia(pinho, (x, y, 0), (rnd.uniform(1.3, 2.3),) * 3); feitas += 1
    bpy.data.objects.remove(pinho)
    folha = cone(0.035, 0, 1.0, (0, 0, 0), 'verde2', 4); seixo = esfera(0.35, (0, 0, 0), 'cinza_claro', sub=1); miudos = []
    for _ in range(int((x1 - x0) * 8)):                        # capim e pedrinhas na clareira
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        if rnd.random() < 0.75:
            for k in range(3):
                miudos.append(copia(folha, (x + k * 0.07, y + (k % 2) * 0.06, 0.12), (1, 1, rnd.uniform(0.18, 0.34)), (0, (k - 1) * 0.3, 0), True))
        else:
            e = rnd.uniform(0.25, 0.5); miudos.append(copia(seixo, (x, y, 0.1 * e), (e, e, e), propria=True))
    juntar(miudos, 'capim_e_pedras').display.show_shadows = False
    for o in (folha, seixo):
        bpy.data.objects.remove(o)
    for x, y, z, e in ((-16, 70, 34, 4.5), (9, 72, 38, 5), (26, 70, 30, 4), (-32, 74, 40, 4)):
        nuvem((x, y, z), e, 'creme')


def musaranho(loc, esc=1.0, cor='destaque_escuro', rot_z=0.0, nome='musaranho'):
    """musaranho de perfil (focinho para +x), ~2,2 de corpo + cauda; devolve (raiz, pelo): pinte o `pelo` com cores()"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc); raiz.rotation_euler = (0, 0, math.radians(rot_z)); pelo = []
    def bola(r, p, c, s=(1, 1, 1), sub=2):
        o = esfera(r, p, c, pai=raiz, sub=sub); o.scale = s; return o
    pelo.append(bola(0.55, (-0.25, 0, 0.62), cor, (1.35, 0.9, 0.92)))     # corpo
    pelo.append(bola(0.4, (0.5, 0, 0.62), cor, (1.2, 0.88, 0.88)))        # cabeça
    pelo.append(cone(0.27, 0.07, 0.75, (1.1, 0, 0.55), cor, 10, rot=(0, math.radians(100), 0), pai=raiz))   # focinho comprido
    bola(0.085, (1.5, 0, 0.48), 'pele')                                   # nariz
    bola(0.42, (-0.2, 0, 0.42), 'pele', (1.5, 0.85, 0.7))                 # barriga
    for sy in (-1, 1):
        bola(0.05, (0.8, sy * 0.25, 0.72), 'grafite')                     # olho minúsculo
        o = bola(0.15, (0.36, sy * 0.3, 0.9), 'pele', (0.8, 0.4, 1.0))    # orelha
        for x in (-0.65, 0.35):                                           # patas
            osso((x, sy * 0.26, 0.4), (x + 0.06, sy * 0.3, 0.06), 0.06, 'pele', pai=raiz)
            caixa((0.24, 0.12, 0.06), (x + 0.12, sy * 0.3, 0.03), 'pele', pai=raiz, chanfro=0.02)
        for k in range(3):                                                # bigodes
            osso((1.3, sy * 0.08, 0.52), (1.22 + k * 0.1, sy * 0.42, 0.42 + k * 0.12), 0.008, 'creme', pai=raiz, lados=4)
    ps = [(-0.9, 0, 0.55), (-1.25, 0.05, 0.35), (-1.65, 0.1, 0.2), (-2.05, 0.05, 0.16)]
    for a, b, r in zip(ps, ps[1:], (0.075, 0.06, 0.045)):                 # cauda
        osso(a, b, r, 'pele', pai=raiz)
    return raiz, pelo


def cranio(loc, esc=1.0, rot_z=0.0, nome='cranio'):
    """crânio de musaranho de perfil (focinho para +x), ~2,6 de comprimento; devolve (raiz, dentes): anime a cor dos dentes com cores()"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc); raiz.rotation_euler = (0, 0, math.radians(rot_z)); dentes = []
    o = esfera(0.55, (-0.6, 0, 0.8), 'creme', pai=raiz); o.scale = (1.2, 0.9, 0.85)           # caixa craniana
    cone(0.42, 0.16, 1.7, (0.55, 0, 0.75), 'creme', 10, rot=(0, math.radians(93), 0), pai=raiz)   # focinho
    for sy in (-1, 1):
        o = esfera(0.13, (0.1, sy * 0.34, 0.86), 'grafite', pai=raiz); o.scale = (1.4, 0.5, 0.9)   # órbita
        osso((-0.55, sy * 0.3, 0.32), (1.2, sy * 0.1, 0.3), 0.075, 'creme', pai=raiz)          # mandíbula
        osso((-0.55, sy * 0.3, 0.32), (-0.65, sy * 0.34, 0.7), 0.09, 'creme', pai=raiz)
        for k in range(7):                                                                    # dentes de cima e de baixo
            x = 0.1 + k * 0.165; y = sy * (0.27 - k * 0.025)
            dentes.append(cone(0.07, 0.0, 0.2, (x, y, 0.53), 'cinza_claro', 5, rot=(math.pi, 0, 0), pai=raiz))
            dentes.append(cone(0.055, 0.0, 0.14, (x + 0.08, y * 0.9, 0.41), 'cinza_claro', 5, pai=raiz))
    for sz, z in ((1, 0.56), (-1, 0.36)):                                                     # incisivos para a frente
        dentes.append(cone(0.09, 0.0, 0.36, (1.42, 0, z), 'cinza_claro', 6, rot=(0, math.radians(90 + sz * 25), 0), pai=raiz))
    return raiz, dentes


def microscopio(loc, esc=1.0, nome='microscopio'):
    """microscópio de bancada de perfil (ocular para -x), ~2,4 de altura; devolve a raiz (laboratório, ciência)"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((1.5, 1.0, 0.18), (0, 0, 0.09), 'grafite', pai=raiz, chanfro=0.06)
    osso((0.5, 0, 0.1), (0.62, 0, 1.3), 0.15, 'cinza_claro', pai=raiz)                        # braço
    osso((0.62, 0, 1.25), (0.1, 0, 1.75), 0.15, 'cinza_claro', pai=raiz)
    caixa((0.95, 0.8, 0.08), (-0.05, 0, 0.75), 'grafite', pai=raiz, chanfro=0.02)             # mesa da lâmina
    caixa((0.5, 0.24, 0.03), (-0.1, 0, 0.81), 'creme', pai=raiz, chanfro=0.0)                 # lâmina
    cilindro(0.1, 0.4, (-0.1, 0, 0.45), 'destaque', 10, pai=raiz)                             # luz
    osso((-0.1, 0, 0.92), (-0.1, 0, 1.3), 0.1, 'cinza', pai=raiz)                             # objetiva
    osso((-0.1, 0, 1.25), (-0.1, 0, 1.85), 0.19, 'creme', pai=raiz, lados=12)
    osso((-0.1, 0, 1.8), (-0.55, 0, 2.3), 0.13, 'grafite', pai=raiz, lados=12)                # ocular
    for sy in (-1, 1):
        cilindro(0.16, 0.12, (0.6, sy * 0.2, 0.75), 'cinza', 12, rot=(math.radians(90), 0, 0), pai=raiz)
    return raiz


def armadilha(loc, esc=1.0, nome='armadilha'):
    """caixa de captura viva para bichos pequenos, boca para -x, lado da frente vazado; devolve (raiz, porta):
    porta.rotation_euler y = radianos(-85) aberta (deitada para fora), 0 fechada"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((4.2, 1.7, 0.08), (0, 0, 0.04), 'cinza_claro', pai=raiz, chanfro=0.02)
    caixa((4.2, 1.7, 0.08), (0, 0, 1.6), 'cinza_claro', pai=raiz, chanfro=0.02)
    caixa((0.08, 1.7, 1.6), (2.06, 0, 0.8), 'cinza_claro', pai=raiz, chanfro=0.02)
    caixa((4.2, 0.06, 1.6), (0, 0.82, 0.8), 'cinza', pai=raiz, chanfro=0.0)
    for k in range(9):                                                                        # grade da frente
        cilindro(0.03, 1.55, (-2.05 + k * 0.512, -0.82, 0.8), 'cinza_claro', 6, pai=raiz, chanfro=0.0)
    porta = vazio((-2.08, 0, 0.06), nome + '_porta'); porta.parent = raiz
    caixa((0.07, 1.62, 1.5), (0, 0, 0.76), 'cinza_claro', pai=porta, chanfro=0.02)
    porta.rotation_euler = (0, math.radians(-85), 0)
    return raiz, porta


def arvore_parentesco(loc, esc=1.0, nome='parentesco'):
    """árvore de parentesco de frente para -y (~4 de largura, 4 de altura): tronco, galhos claros e um galho novo laranja;
    devolve (raiz, novo, ponta): `novo` é o grupo do galho (use surgir), `ponta` = (x, z) do fim dele, já na escala"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    def ramo(pts, cor, pai, r=0.07):
        for a, b in zip(pts, pts[1:]):
            osso((a[0], 0, a[1]), (b[0], 0, b[1]), r, cor, pai=pai)
            esfera(r * 1.05, (b[0], 0, b[1]), cor, pai=pai)
    ramo([(0, 0), (0, 1.0)], 'creme', raiz, 0.1)
    ramo([(0, 1.0), (-1.0, 1.6), (-1.0, 2.2)], 'creme', raiz)
    for x in (-1.6, -0.5):
        ramo([(-1.0, 2.2), (x, 2.7), (x, 3.4)], 'creme', raiz); esfera(0.2, (x, 0, 3.5), 'cinza_claro', pai=raiz)
    novo = vazio((0, 0, 1.0), nome + '_novo'); novo.parent = raiz
    ramo([(0, 0), (1.2, 0.7), (1.2, 2.3)], 'destaque', novo, 0.1)
    return raiz, novo, (loc[0] + 1.2 * esc, loc[2] + 3.3 * esc)


# ---------- v20: fogo, bombeiro, escombros e ventilador ----------
def chama(loc, esc=1.0, nome='chama'):
    """labareda low-poly: três línguas laranja com miolo creme; pivô na base (anime com tremer)"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    for x, y, r, h, cor in ((0, 0.05, 0.42, 1.5, 'alerta'), (-0.3, 0, 0.26, 0.9, 'destaque_escuro'), (0.3, 0, 0.26, 1.05, 'destaque_escuro'),
                            (0, -0.2, 0.3, 1.0, 'destaque'), (0, -0.36, 0.16, 0.55, 'creme')):
        cone(r, 0.0, h, (x, y, h / 2), cor, 7, pai=raiz)
    return raiz


def tremer(o, t0, t1, passo=0.14, seed=1):
    """faz a chama tremular: a altura e a largura variam em volta da escala atual entre t0 e t1"""
    rnd = random.Random(seed); e = tuple(o.scale)
    for k in range(int((t1 - t0) / passo) + 1):
        o.scale = (e[0] * rnd.uniform(0.88, 1.1), e[1], e[2] * rnd.uniform(0.75, 1.2)); o.keyframe_insert('scale', frame=f(t0 + k * passo))
    o.scale = e


def bombeiro(loc, esc=1.0, rot_z=0.0, nome='bombeiro'):
    """bombeiro genérico: roupa grafite com faixas creme e capacete laranja-escuro, de frente para -y"""
    raiz = pessoa(loc, 'cinza', nome, esc); raiz.rotation_euler = (0, 0, math.radians(rot_z))
    for z in (0.62, 0.98):
        cilindro(0.335, 0.08, (0, 0, z), 'creme', 10, pai=raiz, chanfro=0.0)
    for dx in (-0.4, 0.4):
        cilindro(0.1, 0.07, (dx, 0, 0.7), 'creme', 8, pai=raiz, chanfro=0.0)
    cilindro(0.38, 0.06, (0, 0, 1.58), 'destaque_escuro', 14, pai=raiz)
    esfera(0.29, (0, 0, 1.6), 'destaque_escuro', pai=raiz)
    caixa((0.16, 0.05, 0.18), (0, -0.29, 1.68), 'creme', pai=raiz, chanfro=0.02)
    return raiz


def escombros(loc, esc=1.0, nome='escombros', seed=6):
    """monte de escombros (~5 de largura) aberto na frente, com brasas no miolo.
    Devolve (raiz, brasas, tampa): `brasas` = lista para cores(); `tampa` = laje de cima (mova para abrir o vão)"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc); rnd = random.Random(seed)
    esfera(1.0, (0, 0.5, 0.55), 'grafite', pai=raiz).scale = (1.35, 0.8, 0.85)          # fundo escuro do miolo
    for k in range(150):
        x, y = rnd.uniform(-2.5, 2.5), rnd.uniform(-1.5, 1.6); topo = 2.0 * math.exp(-(x * x / 2.6 + y * y / 3.0))
        z = rnd.uniform(0.1, max(0.15, topo))
        if abs(x) < 1.2 and y < 0.35 and z < 1.45:                                       # janela aberta para ver o miolo
            continue
        if abs(x) < 0.75 and z > 1.35:                                                  # lugar da tampa
            continue
        o = caixa((rnd.uniform(0.35, 0.9), rnd.uniform(0.3, 0.7), rnd.uniform(0.14, 0.4)), (x, y, z), rnd.choice(['cinza', 'cinza_claro', 'fundo', 'grafite']), pai=raiz, chanfro=0.03)
        o.rotation_euler = tuple(rnd.uniform(-0.45, 0.45) for _ in range(3))
    for a, b in (((-2.3, -0.2, 0.3), (-1.0, 0.3, 2.3)), ((2.4, 0.1, 0.2), (1.15, 0.5, 2.5)), ((1.5, -0.9, 0.15), (2.7, -0.4, 0.7))):
        osso(a, b, 0.09, 'creme', pai=raiz)                                              # vigas caídas
    brasas = []
    for k in range(17):
        o = esfera(rnd.uniform(0.17, 0.3), (rnd.uniform(-0.72, 0.72), rnd.uniform(-0.5, 0.0), rnd.uniform(0.15, 0.75)),
                   ('destaque', 'destaque_escuro', 'alerta')[k % 3], pai=raiz, nome=f'{nome}_brasa{k}', sub=1)
        brasas.append(o)
    tampa = caixa((1.9, 1.3, 0.24), (0, -0.05, 1.55), 'cinza_claro', nome + '_tampa', pai=raiz, chanfro=0.04)
    tampa.rotation_euler = (0, math.radians(5), 0)
    return raiz, brasas, tampa


def ventilador(loc, esc=1.0, rot_z=0.0, nome='ventilador'):
    """ventilador de pé (~2,9 de altura), de frente para -y (rot_z=90 sopra para +x).
    Devolve (raiz, rotor, motor): girar(rotor, t0, t1, voltas) gira as pás; anime a cor do motor (calor)"""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc); raiz.rotation_euler = (0, 0, math.radians(rot_z))
    cilindro(0.62, 0.12, (0, 0.1, 0.06), 'grafite', 20, pai=raiz)
    cilindro(0.07, 1.9, (0, 0.2, 1.0), 'cinza_claro', 10, pai=raiz)
    motor = cilindro(0.26, 0.55, (0, 0.25, 2.0), 'cinza_claro', 14, rot=(math.radians(90), 0, 0), pai=raiz, nome=nome + '_motor')
    rotor = vazio((0, -0.12, 2.0), nome + '_rotor'); rotor.parent = raiz
    for k in range(4):                                                                   # 4 pás inclinadas
        a = k * math.pi / 2
        p = caixa((0.6, 0.04, 0.34), (0.42 * math.cos(a), 0, 0.42 * math.sin(a)), 'destaque', pai=rotor, chanfro=0.1)
        p.rotation_euler = (math.radians(18), -a, 0)
    cilindro(0.15, 0.16, (0, -0.02, 0), 'creme', 14, rot=(math.radians(90), 0, 0), pai=rotor)
    for y, r in ((-0.32, 0.6), (-0.12, 0.88), (0.06, 0.7), (-0.35, 0.3)):                # aros da grade
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.025, major_segments=32, minor_segments=6, location=(0, y, 2.0), rotation=(math.radians(90), 0, 0))
        _fin(bpy.context.object, 'creme', pai=raiz)
    for k in range(12):                                                                  # hastes da grade
        a = k * math.pi / 6; c, sn = math.cos(a), math.sin(a)
        osso((0.12 * c, -0.37, 2 + 0.12 * sn), (0.6 * c, -0.32, 2 + 0.6 * sn), 0.013, 'creme', pai=raiz, lados=5)
        osso((0.6 * c, -0.32, 2 + 0.6 * sn), (0.88 * c, -0.12, 2 + 0.88 * sn), 0.013, 'creme', pai=raiz, lados=5)
    return raiz, rotor, motor


def carro(loc, esc=1.0, cor='cinza', nome='carro'):
    """carro de passeio low-poly (~4 m), frente para +y (vai embora da câmera), traseira com luz de freio para -y.
    Devolve (raiz, freio): cores(freio, [(t, 'alerta'), (t2, 'grafite')]) acende/apaga a luz de freio."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((1.8, 4.0, 0.62), (0, 0, 0.55), cor, pai=raiz, chanfro=0.12)                         # carroceria
    caixa((1.56, 2.0, 0.55), (0, -0.25, 1.1), cor, pai=raiz, chanfro=0.14)                     # cabine
    caixa((1.36, 0.06, 0.38), (0, -1.27, 1.1), 'frio', pai=raiz, chanfro=0.02)                 # vidro traseiro
    caixa((1.36, 0.06, 0.38), (0, 0.77, 1.1), 'frio', pai=raiz, chanfro=0.02)                  # para-brisa
    caixa((1.2, 0.08, 0.14), (0, -2.0, 0.66), 'grafite', pai=raiz, chanfro=0.0)                # placa/para-choque
    freio = caixa((1.66, 0.34, 0.2), (0, -1.86, 0.84), 'grafite', f'{nome}_freio', raiz, chanfro=0.0)   # luz de freio (barra; o topo aparece de cima)
    for x in (-0.86, 0.86):
        for y in (-1.25, 1.25):
            cilindro(0.34, 0.24, (x, y, 0.34), 'grafite', 10, rot=(0, math.radians(90), 0), pai=raiz)
    return raiz, freio


def cenario_rodovia(comp=300, seed=31):
    """ABERTO: rodovia de 3 faixas ao longo de +y (x = -3.5, 0, 3.5), indo até o horizonte; acostamento, faixas
    tracejadas, defensas, postes altos e pórticos de sinalização (detalhe no topo), pasto com árvores e morros ao longe.
    A estrada começa em y=-30 e vai até y=comp."""
    bpy.context.scene.world.color = COR['fundo']
    rnd = random.Random(seed)
    L = comp + 30; yc = (comp - 30) / 2
    caixa((800, 800, 0.1), (0, yc, -0.12), 'verde', chanfro=0.0)                                # pasto até o horizonte
    caixa((11.0, L, 0.06), (0, yc, 0.0), 'grafite', chanfro=0.0)                                # asfalto
    for x in (-6.6, 6.6):
        caixa((2.2, L, 0.05), (x, yc, -0.01), 'cinza', chanfro=0.0)                             # acostamento
        caixa((0.14, L, 0.02), (math.copysign(5.4, x), yc, 0.04), 'creme', chanfro=0.0)        # linha de bordo
        caixa((0.12, L, 0.32), (math.copysign(7.9, x), yc, 0.5), 'cinza_claro', chanfro=0.0)   # defensa metálica
    for y in range(-30, comp, 9):                                                             # faixas tracejadas
        for x in (-1.75, 1.75):
            caixa((0.14, 3.2, 0.02), (x, y + 1.6, 0.04), 'creme', chanfro=0.0)
        for dy in (0.0, 4.5):                                                                 # juntas do concreto: o chão nunca fica liso
            caixa((10.8, 0.07, 0.01), (0, y + dy, 0.035), 'fundo', chanfro=0.0)
        for x in (-7.9, 7.9):                                                                 # pés da defensa
            caixa((0.1, 0.1, 0.6), (x, y, 0.3), 'cinza', chanfro=0.0)
    for y in range(-20, comp, 24):                                                            # postes altos com braço
        for s in (-1, 1):
            caixa((0.18, 0.18, 9.0), (s * 8.6, y, 4.5), 'cinza_claro', chanfro=0.03)
            caixa((2.4, 0.14, 0.14), (s * 7.5, y, 8.9), 'cinza_claro', chanfro=0.0)
            caixa((0.7, 0.36, 0.16), (s * 6.4, y, 8.8), 'creme', chanfro=0.03)
    for y in range(200, comp, 70):                                                            # pórticos de sinalização (longe)
        for s in (-1, 1):
            caixa((0.35, 0.35, 7.4), (s * 7.4, y, 3.7), 'cinza', chanfro=0.04)
        caixa((15.2, 0.4, 0.45), (0, y, 7.2), 'cinza', chanfro=0.04)
        for x, w in ((-3.5, 4.4), (3.2, 5.0)):
            caixa((w, 0.15, 1.7), (x, y - 0.3, 6.1), 'verde2', chanfro=0.05)
            for k in range(2):
                caixa((w * 0.7, 0.05, 0.16), (x, y - 0.4, 6.45 - k * 0.5), 'creme', chanfro=0.0)
    for _ in range(170):                                                                      # árvores dos dois lados
        s = rnd.choice((-1, 1)); x = s * rnd.uniform(11, 60); y = rnd.uniform(-30, comp + 60)
        arvore((x, y), rnd.uniform(1.2, 2.4))
    for k in range(12):                                                                       # serra no horizonte
        x = -220 + k * 40 + rnd.uniform(-10, 10); e = rnd.uniform(26, 44)
        esfera(e, (x, comp + 140 + rnd.uniform(-20, 20), -e * 0.35), ('verde2', 'cinza')[k % 2], sub=1).scale = (1.8, 1.0, 0.9)
    for k in range(26):                                                                       # nuvens baixas e altas
        nuvem((rnd.uniform(-90, 90), comp + rnd.uniform(-20, 110), rnd.uniform(16, 50)), rnd.uniform(8, 15), 'cinza')


# ---------- v9: porto (comércio exterior, tarifas, importação, frete marítimo) ----------
def conteiner(loc, cor='cinza', esc=1.0, rot_z=0.0, nome='conteiner', simples=False):
    """contêiner de navio (6 x 2,4 x 2,6 m) com nervuras nas laterais e portas em +x. Comprimento em x.
    simples=True: só o bloco com duas faixas (para pilhas de fundo; bem mais leve de montar).
    Devolve (raiz, corpo): anime a cor do corpo com trocar_cor/cores."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc); raiz.rotation_euler[2] = math.radians(rot_z)
    corpo = caixa((6.0, 2.4, 2.6), (0, 0, 1.3), cor, f'{nome}_corpo', raiz, chanfro=0.0 if simples else 0.05)
    if simples:
        for x in (-2.95, 2.95):
            caixa((0.12, 2.44, 2.62), (x, 0, 1.3), 'grafite', pai=raiz, chanfro=0.0)
        return raiz, corpo
    for k in range(11):                                                                    # nervuras (as "costelas" da lata)
        x = -2.5 + k * 0.5
        for y in (-1.22, 1.22):
            caixa((0.12, 0.06, 2.3), (x, y, 1.3), 'grafite', pai=raiz, chanfro=0.0)
    for y in (-0.6, 0.6):                                                                  # portas no fim (+x) com trancas
        caixa((0.06, 1.1, 2.3), (3.02, y, 1.3), 'grafite', pai=raiz, chanfro=0.0)
        caixa((0.1, 0.08, 2.2), (3.06, y * 0.5, 1.3), 'cinza_claro', pai=raiz, chanfro=0.0)
    for x in (-2.9, 2.9):                                                                  # quinas reforçadas
        for y in (-1.15, 1.15):
            caixa((0.2, 0.2, 2.62), (x, y, 1.3), 'grafite', pai=raiz, chanfro=0.0)
    return raiz, corpo


def navio(loc, esc=1.0, nome='navio', seed=4):
    """navio porta-contêiner (~34 m) com casco escuro, ponte de comando creme na popa (-x) e
    contêineres empilhados no convés. Comprimento em x. Devolve a raiz (mova para atracar/zarpar)."""
    rnd = random.Random(seed)
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((34.0, 7.0, 3.0), (0, 0, 0.6), 'grafite', pai=raiz, chanfro=0.3)                 # casco
    caixa((34.2, 7.1, 0.5), (0, 0, -0.6), 'alerta', pai=raiz, chanfro=0.1)                 # faixa vermelha na linha d'água
    cone(3.5, 0.6, 4.0, (18.0, 0, 0.6), 'grafite', 4, rot=(0, math.radians(90), math.radians(45)), pai=raiz)   # proa
    caixa((4.0, 6.0, 5.0), (-14.0, 0, 4.6), 'creme', pai=raiz, chanfro=0.15)               # ponte de comando
    caixa((4.4, 6.6, 0.4), (-14.0, 0, 7.3), 'cinza', pai=raiz, chanfro=0.05)
    caixa((0.1, 5.0, 0.7), (-11.95, 0, 6.2), 'frio', pai=raiz, chanfro=0.0)                # janelas
    cilindro(0.6, 3.0, (-15.0, 0, 9.0), 'cinza', 8, pai=raiz)                             # chaminé
    cores_c = ('cinza', 'frio', 'cinza_claro', 'verde2', 'destaque_escuro', 'cinza')
    for i in range(4):                                                                     # pilhas de contêineres no convés
        for j in range(2):
            for k in range(rnd.randint(1, 3)):
                conteiner((-6.5 + i * 6.3, -1.3 + j * 2.6, 2.1 + k * 2.6), rnd.choice(cores_c), 1.0, 0, f'{nome}_c{i}{j}{k}', simples=True)[0].parent = raiz
    return raiz


def guindaste(loc, esc=1.0, nome='guindaste'):
    """guindaste de cais (pórtico STS) com lança comprida sobre a água (+y) e um carrinho com cabo.
    Devolve (raiz, gancho): mova o gancho (filho da raiz) para pegar/largar um contêiner."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    for x in (-4.5, 4.5):
        for y in (-3.0, 3.0):
            caixa((0.7, 0.7, 16.0), (x, y, 8.0), 'destaque_escuro', pai=raiz, chanfro=0.05)   # pernas
        caixa((0.6, 6.6, 0.6), (x, 0, 6.0), 'destaque_escuro', pai=raiz, chanfro=0.03)          # travessas
        caixa((1.6, 7.6, 0.6), (x, 0, 0.3), 'grafite', pai=raiz, chanfro=0.05)                  # trilhos/rodas
    for x in (-4.5, 4.5):
        caixa((0.8, 34.0, 1.0), (x, 8.0, 16.5), 'destaque_escuro', pai=raiz, chanfro=0.05)     # lança (vai para a água)
    caixa((10.0, 1.0, 1.0), (0, -3.0, 16.5), 'destaque_escuro', pai=raiz, chanfro=0.05)
    caixa((10.0, 1.0, 1.0), (0, 24.0, 16.5), 'destaque_escuro', pai=raiz, chanfro=0.05)
    caixa((4.0, 4.0, 3.0), (0, -6.0, 17.5), 'creme', pai=raiz, chanfro=0.1)                    # casa de máquinas
    gancho = vazio((0, 6.0, 9.0), f'{nome}_gancho'); gancho.parent = raiz
    caixa((3.0, 2.0, 0.8), (0, 0, 7.8), 'cinza', pai=gancho, chanfro=0.05)                     # carrinho lá em cima
    for x in (-0.8, 0.8):
        caixa((0.06, 0.06, 7.2), (x, 0, 3.8), 'cinza_claro', pai=gancho, chanfro=0.0)          # cabos
    caixa((6.2, 2.6, 0.3), (0, 0, 0.15), 'cinza', pai=gancho, chanfro=0.03)                    # quadro que agarra o contêiner
    return raiz, gancho


def brinquedo(loc, esc=1.0, cor='destaque', nome='brinquedo'):
    """robozinho de brinquedo (~1 m) de frente para -y: corpo, cabeça com olhos, antena e braços.
    Devolve (raiz, corpo)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    corpo = caixa((0.6, 0.4, 0.55), (0, 0, 0.55), cor, f'{nome}_corpo', raiz, chanfro=0.08)
    caixa((0.5, 0.38, 0.38), (0, 0, 1.05), cor, pai=raiz, chanfro=0.08)                     # cabeça
    for x in (-0.12, 0.12):
        esfera(0.06, (x, -0.2, 1.08), 'creme', pai=raiz, sub=1)                              # olhos
        caixa((0.14, 0.16, 0.3), (x * 1.3, 0, 0.14), 'grafite', pai=raiz, chanfro=0.03)     # pernas
    for x in (-0.38, 0.38):
        caixa((0.12, 0.14, 0.42), (x, 0, 0.6), 'destaque_escuro', pai=raiz, chanfro=0.03)   # braços
    caixa((0.3, 0.05, 0.16), (0, -0.21, 0.6), 'grafite', pai=raiz, chanfro=0.0)              # painel no peito
    cilindro(0.025, 0.25, (0, 0, 1.36), 'cinza_claro', 6, pai=raiz)
    esfera(0.06, (0, 0, 1.5), 'alerta', pai=raiz, sub=1)
    return raiz, corpo


def cenario_porto(seed=41):
    """ABERTO: porto de contêineres. Cais de concreto em placas (y de -40 a 6, z = 0) com borda,
    cabeços e faixa amarela; pilhas de contêineres nas laterais (x < -9 e x > 9); postes de luz;
    mar até o horizonte (y > 6) com a outra margem: morros, cidade baixa e chaminés ao longe (y ~ 90).
    O miolo do cais (|x| < 8, y de -16 a 5) fica livre para a cena."""
    bpy.context.scene.world.color = COR['fundo']
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=40, size=1, location=(0, 110, -1.2))
    o = bpy.context.object; o.scale = (420, 220, 1)
    for v in o.data.vertices:
        v.co.z = rnd.uniform(-0.12, 0.12)
    _fin(o, 'frio', 'agua')
    caixa((140, 46, 1.4), (0, -17, -0.7), 'cinza', chanfro=0.0)                              # cais de concreto
    for x in range(-70, 71, 4):                                                              # juntas das placas (o chão nunca fica liso)
        caixa((0.08, 46, 0.02), (x, -17, 0.01), 'fundo', chanfro=0.0)
    for y in range(-40, 6, 4):
        caixa((140, 0.08, 0.02), (0, y, 0.01), 'fundo', chanfro=0.0)
    caixa((140, 0.4, 0.03), (0, 4.2, 0.02), 'destaque', chanfro=0.0)                         # faixa de segurança na borda
    caixa((140, 0.6, 0.5), (0, 5.8, 0.0), 'grafite', chanfro=0.05)                           # borda do cais
    for x in range(-60, 61, 8):                                                              # cabeços de amarração
        cilindro(0.3, 0.6, (x, 5.2, 0.3), 'grafite', 8)
    for y in (2.5, -1.5):                                                                    # trilhos do guindaste
        caixa((140, 0.2, 0.06), (0, y, 0.03), 'cinza_claro', chanfro=0.0)
    cores_c = ('cinza', 'frio', 'cinza_claro', 'verde2', 'destaque_escuro', 'fundo', 'creme')
    for lado in (-1, 1):                                                                     # pátio: pilhas dos dois lados
        for i in range(5):
            for j in range(6):
                x = lado * (12.0 + i * 6.6); y = -34 + j * 3.0
                for k in range(rnd.randint(1, 4)):
                    conteiner((x, y, k * 2.6), rnd.choice(cores_c), 1.0, 0, f'pat{lado}_{i}{j}{k}', simples=True)
    for x in (-10.0, 10.0):                                                                  # postes altos de luz
        for y in (-30.0, -14.0, 2.0):
            caixa((0.3, 0.3, 18.0), (x, y, 9.0), 'cinza_claro', chanfro=0.03)
            caixa((2.2, 0.8, 0.4), (x, y, 18.0), 'creme', chanfro=0.05)
    for k in range(9):                                                                       # outra margem: morros
        e = rnd.uniform(14, 26)
        esfera(e, (-120 + k * 30 + rnd.uniform(-6, 6), 110 + rnd.uniform(-10, 10), -e * 0.45), ('verde2', 'cinza')[k % 2], sub=1).scale = (1.8, 1.0, 0.8)
    for k in range(40):                                                                      # cidade baixa e chaminés ao longe
        x = rnd.uniform(-90, 90); w = rnd.uniform(3, 7); h = rnd.uniform(3, 14)
        caixa((w, w, h), (x, 92 + rnd.uniform(-4, 4), h / 2 - 1.0), rnd.choice(('cinza', 'fundo', 'cinza_claro')), chanfro=0.1)
    for k in range(6):
        cilindro(0.9, 14, (rnd.uniform(-60, 60), 95, 6), 'cinza_claro', 8)
    for k in range(22):                                                                      # nuvens (o topo do quadro não fica liso)
        nuvem((rnd.uniform(-90, 90), rnd.uniform(60, 150), rnd.uniform(18, 40)), rnd.uniform(6, 12), 'cinza')


def petroleiro(loc, esc=1.0, nome='petroleiro'):
    """petroleiro (~30 m, comprimento em x, proa em +x): casco grafite com faixa vermelha na linha d'água,
    convés plano com tubulações e ponte de comando creme na popa (-x). O fundo do casco fica bem visível
    de baixo d'água. Devolve a raiz (mova para o navio passar)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((30.0, 6.0, 3.4), (0, 0, 0.4), 'grafite', pai=raiz, chanfro=0.4)                 # casco
    caixa((30.2, 6.1, 0.5), (0, 0, -0.2), 'alerta', pai=raiz, chanfro=0.1)                 # faixa na linha d'água
    cone(3.0, 0.5, 3.4, (16.6, 0, 0.4), 'grafite', 4, rot=(0, math.radians(90), math.radians(45)), pai=raiz)   # proa
    for k in range(5):                                                                     # tampas dos tanques no convés
        cilindro(0.9, 0.3, (-6 + k * 4.2, 0, 2.25), 'cinza', 10, pai=raiz)
    caixa((24.0, 0.25, 0.25), (1.0, 1.6, 2.3), 'cinza_claro', pai=raiz, chanfro=0.0)       # tubulação
    caixa((24.0, 0.25, 0.25), (1.0, -1.6, 2.3), 'cinza_claro', pai=raiz, chanfro=0.0)
    caixa((3.6, 5.2, 4.2), (-12.6, 0, 4.2), 'creme', pai=raiz, chanfro=0.15)               # ponte de comando
    caixa((0.1, 4.4, 0.6), (-10.75, 0, 5.4), 'frio', pai=raiz, chanfro=0.0)                # janelas
    cilindro(0.5, 2.4, (-13.6, 0, 7.4), 'cinza', 8, pai=raiz)                              # chaminé
    return raiz


def mina_naval(loc, esc=1.0, nome='mina'):
    """mina de fundo (de influência, sem 'chifres'): corpo cilíndrico baixo grafite com cúpula e um anel
    de sensores laranja; fica pousada no fundo do mar. Devolve (raiz, sensor): anime o sensor com cores()
    ou piscar() quando ela 'sente' o navio (minas, Ormuz, guerra explicada)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    cilindro(1.0, 0.7, (0, 0, 0.35), 'grafite', 14, pai=raiz, chanfro=0.08)                # corpo
    esfera(0.85, (0, 0, 0.7), 'cinza', pai=raiz).scale = (1.0, 1.0, 0.45)                  # cúpula
    sensor = cilindro(1.04, 0.14, (0, 0, 0.55), 'destaque', 14, nome=f'{nome}_sensor', pai=raiz, chanfro=0.0)
    cilindro(0.12, 0.4, (0, 0, 1.2), 'cinza_claro', 8, pai=raiz)                           # haste do sensor
    for a in range(4):                                                                     # pés
        ang = a * math.pi / 2 + math.pi / 4
        caixa((0.3, 0.3, 0.12), (math.cos(ang) * 0.8, math.sin(ang) * 0.8, 0.04), 'cinza', pai=raiz, chanfro=0.02)
    return raiz, sensor


def aviao(loc, esc=1.0, nome='aviao', aberto=False, fileiras=10):
    """avião de passageiros (~12 m, comprimento em x, nariz em +x). aberto=True tira o teto e mostra a
    cabine com fileiras de poltronas (4 por fileira) para colorir por lote/preço.
    Devolve (raiz, poltronas): poltronas = lista de fileiras, cada uma com 4 assentos (vazia se fechado)."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    L = 12.0
    if aberto:
        caixa((L, 2.2, 0.15), (0, 0, 0.6), 'cinza', pai=raiz, chanfro=0.03)                # piso da cabine
        for s in (-1, 1):
            caixa((L, 0.15, 1.1), (0, s * 1.12, 1.1), 'creme', pai=raiz, chanfro=0.04)      # paredes baixas
        caixa((L, 2.3, 0.6), (0, 0, 0.25), 'creme', pai=raiz, chanfro=0.2)                 # barriga
    else:
        cilindro(1.15, L, (0, 0, 1.0), 'creme', 14, rot=(0, math.radians(90), 0), pai=raiz, chanfro=0.0)   # fuselagem
        for k in range(14):                                                                # janelinhas
            caixa((0.22, 0.04, 0.28), (-4.6 + k * 0.7, -1.14, 1.35), 'frio', pai=raiz, chanfro=0.0)
    cone(1.15, 0.25, 2.2, (L / 2 + 1.1, 0, 1.0), 'creme', 14, rot=(0, math.radians(90), 0), pai=raiz)    # nariz
    caixa((0.5, 0.02, 0.3), (L / 2 + 0.8, -0.95, 1.45), 'grafite', pai=raiz, chanfro=0.0)                # para-brisa
    cone(1.15, 0.3, 2.6, (-L / 2 - 1.3, 0, 1.25), 'creme', 14, rot=(0, math.radians(-90), 0), pai=raiz)  # cauda
    caixa((1.8, 0.15, 2.2), (-L / 2 - 1.6, 0, 2.6), 'destaque', pai=raiz, chanfro=0.05)                  # leme (laranja)
    caixa((1.2, 3.6, 0.1), (-L / 2 - 1.6, 0, 1.4), 'cinza_claro', pai=raiz, chanfro=0.02)                # estabilizador
    for s in (-1, 1):                                                                      # asas e motores
        a = caixa((2.6, 6.5, 0.16), (0.4, s * 4.2, 0.7), 'cinza_claro', pai=raiz, chanfro=0.04)
        a.rotation_euler = (0, 0, math.radians(-s * 12))
        cilindro(0.45, 1.6, (1.0, s * 3.4, 0.2), 'cinza', 12, rot=(0, math.radians(90), 0), pai=raiz)
    poltronas = []
    if aberto:
        for i in range(fileiras):
            x = -L / 2 + 1.0 + i * (L - 2.0) / (fileiras - 1)
            fila = []
            for y in (-0.75, -0.35, 0.35, 0.75):
                p = vazio((x, y, 0.68), f'{nome}_p{i}_{len(fila)}'); p.parent = raiz
                caixa((0.36, 0.34, 0.14), (0, 0, 0.1), 'cinza_claro', nome=f'{nome}_ps{i}_{len(fila)}', pai=p, chanfro=0.03)
                caixa((0.1, 0.34, 0.45), (-0.16, 0, 0.35), 'cinza_claro', nome=f'{nome}_pe{i}_{len(fila)}', pai=p, chanfro=0.03)
                fila.append(p)
            poltronas.append(fila)
    return raiz, poltronas


def submarino(loc, esc=1.0, nome='submarino'):
    """submarino (~16 m, comprimento em x, proa em +x): casco cinza (contrasta com o fundo escuro) com pontas arredondadas, vela
    (torre) no alto, lemes em cruz e hélice na popa (-x); uma escotilha laranja na lateral marca o reator.
    Devolve (raiz, helice, reator): girar(helice, t0, t1, voltas, eixo=0) gira a hélice."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    cilindro(1.3, 12.0, (0, 0, 0), 'cinza', 16, rot=(0, math.radians(90), 0), pai=raiz, chanfro=0.0)    # casco
    esfera(1.3, (6.0, 0, 0), 'cinza', pai=raiz).scale = (1.9, 1.0, 1.0)                                  # proa
    cone(1.3, 0.25, 4.0, (-8.0, 0, 0), 'cinza', 16, rot=(0, math.radians(-90), 0), pai=raiz)            # popa
    caixa((2.6, 0.9, 2.0), (2.4, 0, 2.0), 'cinza', pai=raiz, chanfro=0.3)                                # vela
    caixa((1.6, 3.2, 0.12), (2.4, 0, 2.2), 'grafite', pai=raiz, chanfro=0.03)                                # lemes da vela
    caixa((1.2, 3.6, 0.12), (-9.0, 0, 0), 'grafite', pai=raiz, chanfro=0.03)                                 # lemes em cruz
    caixa((1.2, 0.12, 3.6), (-9.0, 0, 0), 'grafite', pai=raiz, chanfro=0.03)
    helice = vazio((-10.2, 0, 0), f'{nome}_helice'); helice.parent = raiz
    cilindro(0.2, 0.4, (0, 0, 0), 'cinza_claro', 8, rot=(0, math.radians(90), 0), pai=helice)
    for k in range(5):
        p = caixa((0.08, 0.35, 1.0), (0, 0, 0.55), 'cinza_claro', pai=helice, chanfro=0.02)
        p.rotation_euler = (0, 0, 0); p.location = (0, math.sin(k * 2 * math.pi / 5) * 0.55, math.cos(k * 2 * math.pi / 5) * 0.55)
        p.rotation_euler = (-k * 2 * math.pi / 5, 0, 0)
    reator = cilindro(0.55, 0.1, (-1.5, -1.28, 0.0), 'destaque', 14, rot=(math.radians(90), 0, 0), nome=f'{nome}_reator', pai=raiz, chanfro=0.0)
    for k in range(6):                                                                     # linha de placas do casco
        caixa((0.06, 0.04, 1.6), (-4.0 + k * 1.8, -1.29, 0.0), 'grafite', pai=raiz, chanfro=0.0)
    return raiz, helice, reator


# ---------- v28: drones de show e base de lançamento (Starship) ----------
def drone_show(loc, esc=1.0, nome='drone'):
    """drone de show de luzes (quadricóptero ~0,5 m na escala 1): corpo grafite, 4 braços com rotores e LED redondo embaixo.
    Devolve (raiz, luz): cores(luz, [(t, 'frio'), ...]) troca a cor do LED; mova a raiz para voar."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    caixa((0.32, 0.32, 0.12), (0, 0, 0), 'grafite', pai=raiz, chanfro=0.04)                  # corpo
    for k in range(4):                                                                     # braços em X com rotores
        a = math.radians(45 + k * 90); x, y = math.cos(a) * 0.32, math.sin(a) * 0.32
        b = caixa((0.46, 0.05, 0.04), (x / 2, y / 2, 0.02), 'cinza', pai=raiz, chanfro=0.0); b.rotation_euler = (0, 0, a)
        cilindro(0.15, 0.02, (x, y, 0.07), 'cinza_claro', 10, pai=raiz, chanfro=0.0)
    luz = esfera(0.11, (0, 0, -0.12), 'destaque', nome=f'{nome}_luz', pai=raiz, sub=1)
    return raiz, luz


def foguete_starship(loc, esc=1.0, nome='starship'):
    """propulsor de foguete reutilizável em pé (~10 m na escala 1, pivô na base): casco de aço cinza-claro, anel de motores
    embaixo, aletas em grade perto do topo e 2 pinos laranja (onde os braços da torre seguram, nas laterais ±y, z ~ 9,2).
    Sem pernas, de propósito. Devolve (raiz, chama, pinos): a chama (apontando para baixo) nasce em escala 0; use surgir/sumir."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    cilindro(0.9, 9.6, (0, 0, 5.0), 'cinza_claro', 18, pai=raiz, chanfro=0.0)                # casco
    for z in (1.6, 3.4, 5.2, 7.0):                                                          # emendas dos anéis de aço
        cilindro(0.915, 0.05, (0, 0, z), 'cinza', 18, pai=raiz, chanfro=0.0)
    cilindro(0.92, 0.25, (0, 0, 9.85), 'cinza', 18, pai=raiz, chanfro=0.0)                   # topo (anel de acoplamento)
    cone(0.95, 0.75, 0.4, (0, 0, 0.0), 'grafite', 18, pai=raiz)                              # saia dos motores
    for k in range(8):                                                                     # bocais dos motores
        a = k * math.pi / 4
        cone(0.12, 0.2, 0.3, (math.cos(a) * 0.5, math.sin(a) * 0.5, -0.32), 'fundo', 8, pai=raiz)
    for k in range(4):                                                                     # aletas em grade
        a = math.radians(45 + k * 90)
        g = caixa((0.9, 0.08, 0.7), (math.cos(a) * 1.25, math.sin(a) * 1.25, 9.0), 'grafite', pai=raiz, chanfro=0.02)
        g.rotation_euler = (0, 0, a)
        for d in (-0.22, 0.0, 0.22):
            q = caixa((0.04, 0.1, 0.6), (math.cos(a) * (1.25 + d), math.sin(a) * (1.25 + d), 9.0), 'cinza', pai=raiz, chanfro=0.0)
            q.rotation_euler = (0, 0, a)
    pinos = [caixa((0.3, 0.35, 0.3), (0, sy * 1.0, 9.45), 'destaque', nome=f'{nome}_pino', pai=raiz, chanfro=0.05) for sy in (-1, 1)]
    chama = vazio((0, 0, -0.4), f'{nome}_chama'); chama.parent = raiz
    for x, y, r, h, cor in ((0, 0, 0.75, 3.2, 'alerta'), (0, 0, 0.55, 2.4, 'destaque'), (0, 0, 0.28, 1.4, 'creme')):
        cone(r, 0.0, h, (x, y, -h / 2), cor, 9, rot=(math.pi, 0, 0), pai=chama)
    chama.scale = (0, 0, 0)
    return raiz, chama, pinos


def torre_captura(loc, esc=1.0, alt=14.0, z_bracos=9.6, nome='torre'):
    """torre de lançamento e captura (treliça de ~14 m, pivô na base) com dois braços gigantes ("hashis") que saem para +x.
    Devolve (raiz, braco_a, braco_b): os braços giram em z na dobradiça; abertos = ±35°, fechados = 0 (paralelos, separados
    ~2,2 m: seguram um foguete em x ~ 3,1 pelos pinos). Ex.: mover(braco_a, t0, t1, (0, 0, 0), prop='rotation_euler')."""
    raiz = vazio(loc, nome); raiz.scale = (esc, esc, esc)
    for x in (-1.0, 1.0):                                                                  # 4 colunas da treliça
        for y in (-1.0, 1.0):
            caixa((0.22, 0.22, alt), (x, y, alt / 2), 'cinza', pai=raiz, chanfro=0.02)
    for z in range(1, int(alt), 2):                                                        # travessas e diagonais
        for lado in ((0, -1.0, 0), (0, 1.0, 0), (-1.0, 0, 90), (1.0, 0, 90)):
            x, y, r = lado
            caixa((2.1, 0.1, 0.1), (x, y, z), 'grafite', pai=raiz, chanfro=0.0).rotation_euler = (0, 0, math.radians(r))
            d = caixa((2.7, 0.08, 0.08), (x, y, z + 1.0), 'grafite', pai=raiz, chanfro=0.0)
            d.rotation_euler = (math.radians(35) if r else 0, math.radians(35) if not r else 0, math.radians(r))
    caixa((2.6, 2.6, 0.5), (0, 0, alt + 0.25), 'grafite', pai=raiz)                        # topo com luz
    esfera(0.2, (0, 0, alt + 0.7), 'alerta', pai=raiz, sub=1)
    caixa((2.4, 2.4, 0.6), (0, 0, z_bracos + 0.9), 'cinza_claro', pai=raiz)                # carro dos braços
    bracos = []
    for sy in (-1, 1):
        b = vazio((1.1, sy * 1.15, z_bracos), f'{nome}_braco{"ab"[sy > 0]}'); b.parent = raiz
        caixa((3.6, 0.45, 0.9), (1.8, 0, 0), 'cinza_claro', pai=b, chanfro=0.06)
        caixa((3.4, 0.5, 0.12), (1.8, 0, 0.5), 'grafite', pai=b, chanfro=0.0)                # trilho no alto do braço
        caixa((0.5, 0.2, 0.25), (2.0, -sy * 0.3, 0.55), 'destaque_escuro', pai=b, chanfro=0.03)  # apoio do pino
        b.rotation_euler = (0, 0, math.radians(sy * 35)); bracos.append(b)
    return raiz, bracos[0], bracos[1]


def cenario_base_lancamento(seed=28):
    """ABERTO: base de lançamento no litoral. Plataforma de concreto em placas (y de -30 a 8, z = 0) com faixas,
    tanques de combustível e prédios baixos nas laterais (|x| > 9), mesa de lançamento em anel ao fundo-esquerda,
    praia e mar até o horizonte (y > 10). O miolo (|x| < 7, y de -12 a 6) fica livre para a torre e o foguete."""
    bpy.context.scene.world.color = COR['fundo']
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=40, size=1, location=(0, 120, -0.9))
    o = bpy.context.object; o.scale = (420, 220, 1)
    for v in o.data.vertices:
        v.co.z = rnd.uniform(-0.12, 0.12)
    _fin(o, 'frio', 'agua')
    caixa((160, 8, 0.6), (0, 13, -0.55), 'cinza_claro', chanfro=0.0)                         # faixa de areia
    caixa((140, 40, 1.0), (0, -11, -0.5), 'cinza', chanfro=0.0)                              # plataforma de concreto
    for x in range(-70, 71, 4):                                                              # juntas das placas
        caixa((0.08, 40, 0.02), (x, -11, 0.01), 'fundo', chanfro=0.0)
    for y in range(-30, 9, 4):
        caixa((140, 0.08, 0.02), (0, y, 0.01), 'fundo', chanfro=0.0)
    for x in (-7.5, 7.5):                                                                    # faixas de segurança
        caixa((0.35, 30, 0.03), (x, -11, 0.02), 'destaque', chanfro=0.0)
    for lado in (-1, 1):                                                                     # tanques de combustível
        for k in range(4):
            x = lado * (12 + k * 4.2); h = rnd.uniform(5, 8)
            cilindro(1.6, h, (x, 2.0, h / 2), ('creme', 'cinza_claro')[k % 2], 14)
            esfera(1.6, (x, 2.0, h), ('creme', 'cinza_claro')[k % 2], sub=1).scale = (1, 1, 0.35)
        for k in range(5):                                                                   # prédios baixos e galpões
            w = rnd.uniform(3, 6); h = rnd.uniform(2, 4.5)
            caixa((w, 4, h), (lado * (11 + k * 6), -14 - rnd.uniform(0, 8), h / 2), rnd.choice(('grafite', 'fundo', 'cinza')), chanfro=0.1)
    for x in (-10.0, 10.0):                                                                  # postes de luz
        for y in (-24.0, -8.0):
            caixa((0.3, 0.3, 14.0), (x, y, 7.0), 'cinza_claro', chanfro=0.03)
            caixa((1.8, 0.7, 0.35), (x, y, 14.0), 'creme', chanfro=0.05)
    mx, my = -14.0, 7.0                                                                      # mesa de lançamento em anel (ao fundo)
    for k in range(6):
        a = k * math.pi / 3
        caixa((0.6, 0.6, 4.0), (mx + math.cos(a) * 2.2, my + math.sin(a) * 2.2, 2.0), 'grafite', chanfro=0.05)
    cilindro(2.6, 0.8, (mx, my, 4.4), 'cinza', 16)
    for x, y, z, e in ((-18, 60, 22, 5), (12, 55, 26, 6), (32, 70, 20, 5), (-40, 70, 18, 6)):
        nuvem((x, y, z), e, 'cinza')
    for k in range(22):                                                                      # camada alta de nuvens (topo do quadro nunca liso)
        nuvem((-70 + k * 6.5 + rnd.uniform(-3, 3), rnd.uniform(60, 80), (34, 52, 70)[k % 3] + rnd.uniform(-4, 4)), rnd.uniform(5, 8), ('cinza', 'cinza_claro')[k % 3 == 0])
