# O Miolo 3D

Vídeos curtos (9:16, ~40 s) que explicam **como funciona** o que está por trás de um assunto em alta. Cada vídeo é uma cena 3D low-poly **gerada inteiramente por código**: o Blender roda como biblioteca Python, sem abrir a interface. Uma narração sintética e as legendas entram por cima da cena, e um robô publica o vídeo em 4 redes.

Perfil: **@omiolo3d** (YouTube Shorts, Instagram, Facebook e TikTok).

| Minas em Ormuz | Casa que não esfria | Ano-Novo em Kiribati |
|---|---|---|
| ![](exemplos/2026-12-27_ormuz-minas/amostra.gif) | ![](exemplos/2026-12-27_casa-forno/amostra.gif) | ![](exemplos/2026-12-28_kiribati-ano-novo/amostra.gif) |

## Como um vídeo nasce

```
roteiro.json ──► cena.py (Blender/bpy) ──► video_mudo.mp4 ──► monta.py ──► final.mp4 ──► posta.py / GitHub Actions
  cenas e         peças e cenários         quadros 720x1280     narração, legenda      YouTube, Instagram,
  tempos          da lib/hype3d.py         motor Workbench       palavra a palavra,     Facebook, TikTok
                                                                 música e sons
```

1. **Roteiro** (`roteiro.json`): 5 a 7 cenas com texto, início e duração. A duração de cada cena sai do número de palavras faladas.
2. **Cena 3D** (`cena.py`): monta o cenário e as peças, anima a câmera e os objetos com base nos tempos do roteiro e renderiza os quadros. Uma prévia de 8 quadros passa por uma checagem automática (`lib/checa_quadros.py`) que reprova quadro vazio e faixa lisa no topo e na base do vídeo.
3. **Montagem** (`pc/monta.py`): gera a narração com o [Kokoro](https://github.com/thewh1teagle/kokoro-onnx), reescreve números e símbolos do jeito que se fala ("R$ 1.743" → "mil setecentos e quarenta e três reais"), desenha a legenda palavra a palavra e os rótulos e mixa música e efeitos com o ffmpeg.
4. **Postagem** (`pc/posta.py` + `automacao/posta.yml`): sobe o vídeo pelas APIs do YouTube, da Meta (Instagram/Facebook) e do TikTok. No GitHub Actions, o vídeo entra numa fila (um branch por vídeo) e sai um por dia. Os tokens ficam nos Secrets do repositório e são renovados sozinhos (`pc/ci.py`).

## Biblioteca 3D

`lib/hype3d.py` reúne mais de 100 peças e cenários low-poly (petroleiro, mina naval, submarino, avião com cabine aberta, estádio, fundo do mar, globo...) e as animações comuns (surgir, voar, girar, trocar de cor). Todas as cores saem de uma paleta única (`lib/paleta.py`). O catálogo com a miniatura de cada peça está em [`assets/catalogo.md`](assets/catalogo.md) e é gerado por `lib/catalogo.py`.

## Rodar um exemplo

```bash
pip install bpy==5.2.3                       # Blender como módulo Python
cd exemplos/2026-12-28_kiribati-ano-novo
python3 cena.py preview                      # 8 quadros em prev/
python3 cena.py final                        # todos os quadros em out/
ffmpeg -framerate 30 -i out/q_%04d.png -c:v libx264 -pix_fmt yuv420p video_mudo.mp4
```

Os comentários do código estão em português e comparam o Python com o C#.

## O que não está aqui

Este repositório é uma vitrine. Não fazem parte dele as chaves e tokens das redes, a pasta de métricas e as regras de pauta e roteiro do perfil. As trilhas musicais e os efeitos sonoros também ficam de fora; os efeitos podem ser recriados com `lib/sons.py`.

Fonte das legendas: Lilita One (SIL Open Font License, em `assets/LICENCAS`).
