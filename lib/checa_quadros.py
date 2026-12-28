"""Checagem automática dos quadros da prévia (antes do render final).

Uso (na nuvem, dentro da pasta do vídeo, depois de `python3 cena.py preview`):
    python3 ../../lib/checa_quadros.py prev
    python3 ../../lib/checa_quadros.py video_mudo.mp4     (também aceita o vídeo: tira 8 quadros com o ffmpeg)

Saída: uma linha por quadro com OK ou o problema, e código de saída 1 se algo falhou
(= return 1 de um Main() em C#; o Claude usa isso para não seguir para o render com erro).
"""
# ---------------------------------------------------------------------------------------------
# O que é checado (regras fixas da skill hype-cena):
#   1. FAIXA LISA no topo/base: o Facebook/Instagram chamam de "borda" uma faixa de cor quase
#      uniforme em cima ou embaixo e distribuem menos o Reels. Medimos, em cada linha de pixels
#      dos 15% de cima e de baixo, o quanto a cor varia (desvio padrão). Se a maioria das linhas
#      é "chapada", a faixa é lisa.
#   2. QUADRO 0 VAZIO: o primeiro quadro precisa mostrar o objeto principal grande. Medimos se o
#      miolo do quadro (centro) tem conteúdo diferente do fundo; miolo uniforme = sala vazia.
# Os rótulos amarelos NÃO estão nos quadros (o monta.py desenha depois), então não entram aqui.
#
# Python para quem vem do C#:
#   numpy = arrays numéricos rápidos (pense num double[,] com operações prontas: .std(), .mean())
#   PIL (Pillow) = abrir imagens (System.Drawing.Bitmap)
# ---------------------------------------------------------------------------------------------
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

FAIXA = 0.15          # fração da altura checada em cima e embaixo
LINHA_LISA = 3.0      # desvio padrão (0–255) abaixo do qual uma linha de pixels é "chapada"
MAX_LISAS = 0.6       # se mais de 60% das linhas da faixa forem chapadas, a faixa é lisa
MIOLO_VAZIO = 6.0     # desvio padrão do centro do quadro 0 abaixo disso = quadro vazio


def cinza(caminho):
    """Abre a imagem em tons de cinza como array 2D de floats (linhas x colunas)."""
    return np.asarray(Image.open(caminho).convert('L'), dtype=np.float32)


def faixa_lisa(img, de_cima):
    """True se a faixa de cima (ou de baixo) é quase toda de linhas chapadas."""
    h = img.shape[0]                           # shape = (altura, largura), como GetLength(0)
    n = max(1, int(h * FAIXA))
    faixa = img[:n] if de_cima else img[-n:]   # fatiamento: primeiras/últimas n linhas
    desvio_por_linha = faixa.std(axis=1)       # std de cada linha (axis=1 = ao longo das colunas)
    return (desvio_por_linha < LINHA_LISA).mean() > MAX_LISAS   # média de bools = fração True


def miolo_vazio(img):
    """True se o centro do quadro (metade do meio) é praticamente uniforme."""
    h, w = img.shape
    centro = img[h // 4: 3 * h // 4, w // 4: 3 * w // 4]   # // = divisão inteira
    return centro.std() < MIOLO_VAZIO


def quadros_do_video(video, pasta, n=8):
    """Tira n quadros espaçados do vídeo com o ffmpeg e devolve a lista de arquivos."""
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                '-of', 'csv=p=0', str(video)], capture_output=True, text=True).stdout)
    saida = []
    for i in range(n):
        t = 0 if i == 0 else dur * i / n
        arq = Path(pasta) / f'q_{t:05.1f}.png'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', str(video),
                        '-frames:v', '1', str(arq)], check=True)
        saida.append(arq)
    return saida


def checar(arquivos):
    falhas = 0
    for i, arq in enumerate(sorted(arquivos)):   # enumerate = for com índice
        img = cinza(arq)
        problemas = []
        if faixa_lisa(img, True):
            problemas.append('topo liso (parece borda)')
        if faixa_lisa(img, False):
            problemas.append('base lisa (parece borda)')
        if i == 0 and miolo_vazio(img):
            problemas.append('quadro 0 vazio (sem objeto principal no centro)')
        print(f"{'OK   ' if not problemas else 'FALHA'} {arq.name}  {'; '.join(problemas)}")
        falhas += bool(problemas)
    print(f'\n{falhas} quadro(s) com problema.' if falhas else '\nTodos os quadros OK.')
    return 1 if falhas else 0


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    alvo = Path(sys.argv[1])
    if alvo.is_dir():
        arqs = list(alvo.glob('*.png'))
        sys.exit(checar(arqs))
    with tempfile.TemporaryDirectory() as tmp:   # pasta temporária apagada no fim (using)
        sys.exit(checar(quadros_do_video(alvo, tmp)))
