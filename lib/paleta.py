"""Paleta única do O Miolo (tirada da logo). Mude aqui e tudo acompanha: biblioteca 3D, cenários e vitrine.

Regra: tons escuros e sólidos, poucas variações; o LARANJA é o único destaque (o "miolo" da cena).
A legenda e os rótulos dos vídeos continuam amarelos e ficam no monta.py.
"""
# Como é usado: lib/hype3d.py faz `from paleta import P, LEGADO` e monta o dicionário COR.
# Nas cenas, as cores são sempre pelo NOME (ex.: 'destaque'), nunca por número — assim, mudar
# um hex aqui muda todos os vídeos e miniaturas de uma vez (como um arquivo de tema/CSS).

# Dicionário nome -> cor em hexadecimal (o formato que você vê em editores de imagem).

HEX = {
    'fundo':          '#2D343A',  # ardósia (fundo da logo)
    'grafite':        '#1E2328',  # objetos escuros
    'cinza':          '#4A535B',  # objetos médios, paredes
    'cinza_claro':    '#8A939B',  # metal, detalhes, colunas
    'creme':          '#E8E2D6',  # contraste claro (pouco uso)
    'destaque':       '#FFA103',  # laranja da logo: o que importa na cena
    'destaque_escuro': '#C46A00',  # base/sombra do destaque
    'frio':           '#5B7A8C',  # contraste frio (quando o tema pede quente x frio)
    'alerta':         '#E0482A',  # perigo, invasão (piscar)
    'pele':           '#C9B4A0',
    'verde':          '#46524B',  # vegetação discreta
    'verde2':         '#55625A',
}


def linear(hexcor):   # hexcor: texto tipo '#FFA103'. Devolve uma tupla (r, g, b) com floats de 0 a 1
    """hex sRGB -> RGB linear (o Blender trabalha em linear; assim o render bate com o hex)"""
    h = hexcor.lstrip('#')                     # TrimStart('#')
    out = []
    for i in (0, 2, 4):                        # pares de dígitos: RR, GG, BB
        c = int(h[i:i + 2], 16) / 255          # h[i:i+2] = Substring(i, 2); int(x, 16) = Convert.ToInt32(x, 16)
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)   # fórmula padrão sRGB -> linear; append = List.Add
    return tuple(out)                          # converte a lista em tupla (imutável)


# "dict comprehension": cria um dicionário novo a partir de outro (como HEX.ToDictionary(kv => kv.Key, kv => linear(kv.Value)))
P = {k: linear(v) for k, v in HEX.items()}

# nomes antigos usados nas cenas -> paleta nova (cenas antigas continuam funcionando)
LEGADO = {
    'grama': 'cinza', 'ceu': 'fundo', 'tronco': 'grafite', 'folha': 'verde', 'folha2': 'verde2',
    'ouro': 'destaque', 'metal': 'cinza_claro', 'escuro': 'grafite', 'pele': 'pele',
    'vermelho': 'alerta', 'gelo': 'frio', 'branco': 'creme', 'amarelo': 'cinza_claro',
    'azul': 'frio', 'laranja': 'destaque_escuro',
}
