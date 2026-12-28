r"""Montagem final no PC (v3): narração Kokoro + efeitos + assinatura sonora + música por clima (com ducking) + legenda + rótulos.

Uso (na raiz do repositório):  py -3.12 pc\monta.py <pasta-do-video>   (ex.: 2026-11-16_inep-ataque)
Opções: --so-voz          gera só a narração (voz_previa.wav) para ouvir antes do render; não precisa do vídeo
        --pausa=0.25      respiro no começo de cada cena (padrão em PAUSA)
        --max=1.25        aceleração máxima quando a fala não cabe na cena (padrão em MAX_VELOCIDADE)
Também funciona dentro da pasta do vídeo, sem argumento.
Precisa na mesma pasta: roteiro.json e video_mudo.mp4
Acervo: procura assets/sons, assets/musica/<clima> e assets/fontes subindo a partir da pasta do vídeo
(funciona com o repositório clonado, ou com pastas sons/, musica/, fontes/ soltas).
Saída: final.mp4 (1080x1920, 30 fps)
"""
# ---------------------------------------------------------------------------------------------
# VISÃO GERAL (roda no SEU PC, porque a voz Kokoro precisa da sua máquina)
# A nuvem entrega um vídeo SEM som (video_mudo.mp4) + o roteiro.json com os tempos. Este script:
#   1) gera a narração de cada cena com a voz pm_alex (Kokoro) e encaixa no tempo da cena;
#   2) soma os efeitos sonoros (assets/sons) nos instantes gravados em roteiro.json["efeitos"];
#   3) escreve a legenda no formato ASS (palavra por palavra, amarela) + rótulos, selos, contador, terminal;
#   4) escolhe a música do clima;
#   5) chama o ffmpeg para juntar vídeo + voz + música (abaixando a música quando a voz fala) + legenda.
#
# Diferente dos outros arquivos, este é um SCRIPT "corrido": o código fica solto no arquivo e roda
# de cima para baixo (não tem `if __name__ == "__main__"`), como um Program.cs com top-level statements.
# ---------------------------------------------------------------------------------------------
import json, os, random, re, subprocess   # json = System.Text.Json; re = Regex; subprocess = Process
import numpy as np                        # arrays numéricos (áudio é um array de amostras)
import soundfile as sf                    # ler/gravar .wav
# A voz (TTS = texto para fala). Dois "motores" com a mesma voz pm_alex:
#  - kokoro (PyTorch): o do seu PC, já instalado;
#  - kokoro_onnx: usado na NUVEM (lá o PyTorch e o site do modelo original ficam bloqueados);
#    baixa o modelo COMPLETO (~310 MB, mesma precisão do PC) do GitHub na primeira vez.
#    É o que a montagem na nuvem usa. (Antes era o int8, comprimido, com a voz um pouco pior.)
try:
    from kokoro import KPipeline
    MOTOR = "kokoro"
except ImportError:
    from kokoro_onnx import Kokoro
    MOTOR = "onnx"

# ---------- ajustes do padrão visual ----------
FONTE = "Arial Black"        # usada só se a fonte do acervo (assets/fontes) não for encontrada
AMARELO = "&H000AD6FF"       # ASS usa BGR: amarelo (255,214,10)
PRETO = "&H00000000"
LEGENDA_TAM, ROTULO_TAM = 115, 96
VOL_MUSICA, VOL_EFEITOS = 0.22, 0.35   # a música abaixa sozinha quando a voz fala
# Granulado leve (0 = desliga). O fundo ardósia liso no topo/base fazia o Facebook achar que o vídeo
# tinha "borda" (tarja) e derrubava a nota de qualidade do Reels. Um ruído quase invisível quebra as
# faixas de cor lisa. Ruído fixo (sem "t") para não inflar o tamanho do arquivo. (desde 08/12/2026)
GRAO = 5

SR = 24000                # amostras por segundo da voz do Kokoro
PAUSA = 0.25              # respiro (s) no começo de cada cena antes da voz entrar (0,15 até 07/12/2026)
MAX_VELOCIDADE = 1.25     # se a fala não couber na cena, acelera até este limite (1,35 até 07/12/2026)
# Trocas de texto só para a VOZ (a legenda continua com a grafia certa). Adicione aqui palavras que ela erra.
PRONUNCIA = {"EUA": "Estados Unidos", "Binance": "Bainénce", "FBI": "éfe bê í", "WTT Finals": "dáblio tê tê Fáinals", "2,7 gramas": "dois vírgula sete gramas", "Chuqin": "Tchutchín", "sétimo set": "sétimo séti", "The Witcher": "dê Uítcher", "Lady Gaga": "Lêidi Gaga", "OpenAI": "Ópen Ei Ái", "2.027 drones": "dois mil e vinte e sete drones", "GPS": "gê pê ésse", "Starship": "Stárchip", "1.743 reais": "mil setecentos e quarenta e três reais", "2,5 por cento": "dois e meio por cento"}


# ---------- texto "para o ouvido" (só a VOZ; legenda e roteiro.json ficam como estão) ----------
# A voz lê símbolos na ordem em que aparecem ("R$ 1 bilhão" saía "real 1 bilhão"). Aqui o texto é
# reescrito como a gente fala: "1 bilhão de reais", "43 por cento", "15 de novembro", "vigésimo primeiro".
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]
MOEDAS = {"R$": ("real", "reais"), "US$": ("dólar", "dólares"), "U$": ("dólar", "dólares"), "€": ("euro", "euros")}
ESCALAS = {"mil": ("mil", "mil"), "mi": ("milhão", "milhões"), "milhão": ("milhão", "milhões"), "milhões": ("milhão", "milhões"),
           "bi": ("bilhão", "bilhões"), "bilhão": ("bilhão", "bilhões"), "bilhões": ("bilhão", "bilhões"),
           "tri": ("trilhão", "trilhões"), "trilhão": ("trilhão", "trilhões"), "trilhões": ("trilhão", "trilhões")}
UNID = ["", "primeir", "segund", "terceir", "quart", "quint", "sext", "sétim", "oitav", "non"]
DEZ = ["", "décim", "vigésim", "trigésim", "quadragésim", "quinquagésim", "sexagésim", "septuagésim", "octogésim", "nonagésim"]
UNIDADES = {"km/h": "quilômetros por hora", "GB": "gigas", "TB": "terabytes", "MB": "megas", "km": "quilômetros"}


def eh_um(numero):
    """singular abaixo de 2 (1 bilhão, 1,5 bilhão); plural a partir de 2 (3,8 bilhões)"""
    return float(numero.replace(".", "").replace(",", ".")) < 2


def ordinal(n, fem):
    """21 -> vigésimo primeiro (até 99)"""
    d, u = divmod(int(n), 10)
    if n == "0" or d > 9:
        return n
    fim = "a" if fem else "o"
    return " ".join(x + fim for x in (DEZ[d], UNID[u]) if x)


def para_voz(texto):
    """Reescreve o texto como se fala. Só para a voz."""
    NUM = r"(\d[\d.]*(?:,\d+)?)"
    esc = "|".join(sorted(ESCALAS, key=len, reverse=True))
    moe = "|".join(re.escape(m) for m in MOEDAS)

    def dinheiro(m):                                         # R$ 3,8 bi -> 3,8 bilhões de reais
        moeda, num, escala = m.group(1), m.group(2), m.group(3)
        um_, varios = MOEDAS[moeda]
        if escala:
            palavra = ESCALAS[escala][0 if eh_um(num) else 1]
            return f"{num} {palavra} de {varios}" if escala != "mil" else f"{num} mil {varios}"
        return f"{num} {um_ if eh_um(num) else varios}"
    texto = re.sub(rf"({moe})\s?{NUM}(?:\s?({esc})\b)?", dinheiro, texto)
    # número + escala abreviada sem moeda: "3,8 bi" -> "3,8 bilhões"
    texto = re.sub(rf"{NUM}\s?(bi|mi|tri)\b", lambda m: f"{m.group(1)} {ESCALAS[m.group(2)][0 if eh_um(m.group(1)) else 1]}", texto)
    texto = re.sub(rf"{NUM}\s?%", r"\1 por cento", texto)                                        # 43% -> 43 por cento
    texto = re.sub(r"\b(\d{1,2})/(\d{1,2})(?:/\d{2,4})?\b",                                       # 15/11 -> 15 de novembro
                   lambda m: f"{m.group(1)} de {MESES[int(m.group(2)) - 1]}" if 1 <= int(m.group(2)) <= 12 else m.group(0), texto)
    texto = re.sub(r"\b(\d{1,2})([ºª°])", lambda m: ordinal(m.group(1), m.group(2) == "ª"), texto)  # 21º -> vigésimo primeiro
    texto = re.sub(r"\b(\d+)x\b", r"\1 vezes", texto)                                            # 10x -> 10 vezes
    texto = re.sub(r"\b(\d{1,2})h(\d{2})\b", r"\1 e \2", texto)                                  # 20h30 -> 20 e 30
    texto = re.sub(r"\b(\d{1,2})h\b", r"\1 horas", texto)                                          # 20h -> 20 horas
    for k, v in UNIDADES.items():
        texto = re.sub(rf"(\d|\bmil|\bmilhão|\bmilhões)\s?{re.escape(k)}(?![\w/])", r"\1 " + v, texto)
    for k, v in PRONUNCIA.items():
        texto = texto.replace(k, v)
    return texto

import sys
# Pasta do vídeo: 1) argumento (py -3.12 pc\monta.py 2026-11-16_inep-ataque, ou o caminho da pasta);
#                 2) a pasta atual; 3) a pasta deste arquivo (cópia antiga dentro do vídeo).
OPCOES = {a.split("=")[0]: (a.split("=") + [""])[1] for a in sys.argv[1:] if a.startswith("--")}
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
PAUSA = float(OPCOES.get("--pausa") or PAUSA)
MAX_VELOCIDADE = float(OPCOES.get("--max") or MAX_VELOCIDADE)
if ARGS:
    alvo = ARGS[0]
    if not os.path.isdir(alvo):     # só o nome? procura em videos/ ao lado de pc/
        alvo = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "videos", alvo)
    os.chdir(alvo)
aqui = os.getcwd()
if not os.path.exists("roteiro.json"):
    aqui = os.path.dirname(os.path.abspath(__file__)); os.chdir(aqui)
r = json.load(open("roteiro.json", encoding="utf-8"))   # lê o JSON como dicionário (dict) — como JsonDocument/Dictionary<string, object>
# r.get("voz", "pm_alex") = valor da chave ou um padrão se não existir (TryGetValue com default)
voz, vel_base, total = r.get("voz", "pm_alex"), r.get("velocidade", 1.1), r["total"]
if MOTOR == "kokoro":
    pipe = KPipeline(lang_code="p")   # "p" = português do Brasil
else:
    import urllib.request
    cache = os.path.join(os.path.expanduser("~"), ".cache", "omiolo")
    os.makedirs(cache, exist_ok=True)
    base_url = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
    MODELO = "kokoro-v1.0.onnx"          # completo; "kokoro-v1.0.int8.onnx" = versão comprimida (voz pior)
    for nome in (MODELO, "voices-v1.0.bin"):
        if not os.path.exists(os.path.join(cache, nome)):
            print(f"baixando {nome}...")
            urllib.request.urlretrieve(base_url + nome, os.path.join(cache, nome))
    onnx = Kokoro(os.path.join(cache, MODELO), os.path.join(cache, "voices-v1.0.bin"))
print(f"voz: {voz} (motor {MOTOR})")


def falar(texto, vel):
    """Gera o áudio de um texto na velocidade `vel` e devolve um array de amostras."""
    texto = para_voz(texto)
    # o Kokoro devolve vários pedaços (um por frase); `_` = variável descartada (como `_` no C#)
    # hasattr(a, "numpy") = "o objeto tem esse método?" (alguns pedaços vêm como tensor do PyTorch)
    if MOTOR == "onnx":
        audio, sr_onnx = onnx.create(texto, voice=voz, speed=vel, lang="pt-br")   # já vem em 24 kHz
        return np.asarray(audio, dtype=np.float32)
    partes = [a.numpy() if hasattr(a, "numpy") else a for _, _, a in pipe(texto, voice=voz, speed=vel)]
    return np.concatenate(partes).astype(np.float32)


# ---------- 1) narração ----------
trilha = np.zeros(int((total + 1) * SR), dtype=np.float32)   # silêncio do tamanho do vídeo (+1 s de folga)
falas = []                                                     # (início, duração, texto) de cada fala, usado na legenda
for c in r["cenas"]:
    vaga = c["dur"] - PAUSA - 0.1                              # tempo disponível para a fala nesta cena
    audio = falar(c["texto"], vel_base)
    if len(audio) / SR > vaga:                                 # não coube: refaz mais rápido (proporcional, com limite)
        vel = min(vel_base * (len(audio) / SR) / vaga, MAX_VELOCIDADE)
        audio = falar(c["texto"], vel)
        print(f"cena {c['id']}: acelerada para {vel:.2f}")    # {vel:.2f} = vel.ToString("F2")
    ini = int((c["inicio"] + PAUSA) * SR)
    fim = min(ini + len(audio), len(trilha))
    trilha[ini:fim] += audio[: fim - ini]                      # cola a fala no lugar certo da trilha
    falas.append((c["inicio"] + PAUSA, len(audio) / SR, c["texto"]))

if "--so-voz" in OPCOES:   # prévia para o pacote de revisão: só a voz, sem efeitos/música/vídeo
    sf.write("voz_previa.wav", trilha[: int(total * SR)], SR)
    print("PRONTO: voz_previa.wav")
    for c in r["cenas"]:
        print(f"  cena {c['id']}: {para_voz(c['texto'])}")
    sys.exit(0)


# ---------- 2) efeitos sonoros do acervo (assets/sons/*.wav) ----------
def achar(sub):
    """procura assets/<sub> ou <sub> subindo a partir da pasta do vídeo (até 4 níveis)"""
    p = aqui
    for _ in range(5):
        for cand in (os.path.join(p, "assets", sub), os.path.join(p, sub)):
            if os.path.isdir(cand):
                return cand
        p = os.path.dirname(p)
    return None


def carregar(caminho):
    """Lê um .wav, converte para mono e reamostra para 24 kHz (a taxa da voz)."""
    a, sr_a = sf.read(caminho, dtype="float32")
    a = a.mean(axis=1) if a.ndim > 1 else a                    # estéreo -> mono (média dos 2 canais)
    return np.interp(np.arange(0, len(a), sr_a / SR), np.arange(len(a)), a).astype(np.float32)


pasta_sons = achar("sons")
SONS = {}                                                      # nome do som -> áudio já carregado
if pasta_sons:
    for x in os.listdir(pasta_sons):
        if x.lower().endswith(".wav"):
            SONS[x[:-4].lower()] = carregar(os.path.join(pasta_sons, x))   # "pop.wav" -> chave "pop"
print("sons do acervo:", len(SONS) or "nenhum (efeitos desligados)")
_pf = achar("fontes")
if _pf and any("lilita" in x.lower() for x in os.listdir(_pf)):
    FONTE = "Lilita One"
print("fonte:", FONTE)

efeitos = np.zeros_like(trilha)


def tocar(t, onda, vol=1.0):
    """Soma o som `onda` na trilha de efeitos a partir do segundo t."""
    i = int(t * SR); j = min(i + len(onda), len(efeitos))
    if 0 <= i < len(efeitos):
        efeitos[i:j] += onda[: j - i] * vol


faltando = set()                                               # set = HashSet<string>
for e in r.get("efeitos", []):                                 # efeitos gravados pelo render: [{"t": 1.2, "tipo": "pop"}, ...]
    if e["tipo"] in SONS:
        tocar(e["t"], SONS[e["tipo"]])
    else:
        faltando.add(e["tipo"])
if faltando:
    print("aviso: sons não encontrados no acervo:", ", ".join(sorted(faltando)))
if "assinatura" in SONS:
    tocar(0.0, SONS["assinatura"], 1.3)
pico = np.max(np.abs(efeitos)) or 1
trilha += efeitos / pico * VOL_EFEITOS                         # efeitos normalizados e mais baixos que a voz
trilha = np.clip(trilha, -1, 1)                                # evita estourar (distorção)
sf.write("narracao.wav", trilha[: int(total * SR)], SR)        # arquivo intermediário: voz + efeitos
print("narração + efeitos ok")


# ---------- 3) legenda: uma palavra por vez, com "pulo" ----------
# ASS (Advanced SubStation Alpha) é um formato de legenda com estilos e animações. Cada linha "Dialogue:"
# diz: camada, início, fim, estilo, ..., texto. O ffmpeg "queima" essa legenda no vídeo.
def ts(t):
    """Segundos -> "h:mm:ss.cc" (formato de tempo do ASS)."""
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def limpa(p):
    """Tira pontuação e põe a 1ª letra maiúscula (cada palavra aparece sozinha na tela)."""
    p = re.sub(r"[.,;:]", "", p)                               # Regex.Replace; r"..." = string "crua" (como @"..." no C#)
    return p[:1].upper() + p[1:]


# Animação ASS de "pulo": a palavra nasce em 70%, cresce a 112% em 90 ms e volta a 100% (tags \fscx/\fscy = escala)
POP = r"{\fscx70\fscy70\t(0,90,\fscx112\fscy112)\t(90,160,\fscx100\fscy100)}"
linhas = []
for ini, dur, texto in falas:
    palavras = [limpa(p) for p in texto.split() if limpa(p)]
    # peso = tamanho da palavra FALADA ("R$" dura "reais", "43%" dura "43 por cento"; cada dígito ~ 4 letras)
    pesos = [len(re.sub(r"\d", "xxxx", para_voz(MOEDAS.get(p, (p, p))[1] if p in MOEDAS else p))) + 3 for p in palavras]
    t = ini
    for p, w in zip(palavras, pesos):                          # zip = percorre 2 listas juntas (Enumerable.Zip)
        d = dur * w / sum(pesos)
        linhas.append(f"Dialogue: 0,{ts(t)},{ts(t + d)},Leg,,0,0,0,,{POP}{p}")
        t += d
for ro in r.get("rotulos", []):
    linhas.append(f"Dialogue: 1,{ts(ro['t'])},{ts(ro['fim'])},Rot,,0,0,0,,{POP}{ro['texto']}")

# selos de status: caixa branca com bolinha colorida (ex.: "● EXPOSTA")
CORES_CHIP = {"vermelho": "&H2A2AE6&", "verde": "&H3CB43C&", "amarelo": "&H0AD6FF&", "azul": "&HE6822A&"}
for c in r.get("chips", []):
    txt = c["texto"].replace("●", "").strip()
    cor = CORES_CHIP.get(c.get("cor", "vermelho"), CORES_CHIP["vermelho"])
    linhas.append(f"Dialogue: 2,{ts(c['t'])},{ts(c['fim'])},Chip,,0,0,0,,{POP}{{\\c{cor}}}●{{\\c&H222222&}} {txt}")

# contador de progresso no canto (vídeos em lista: "PASSO 2/5")
cont = r.get("contador") or {}
if cont.get("marcas"):
    marcas = cont["marcas"] + [total]
    for k in range(len(cont["marcas"])):
        linhas.append(f"Dialogue: 2,{ts(marcas[k])},{ts(marcas[k + 1])},Cont,,0,0,0,,{POP}{cont['rotulo']} {k + 1}/{cont['total']}")

# janela de terminal com efeito de digitação (temas de tecnologia)
for te in r.get("terminal", []):
    texto, t0, t1 = te["texto"], te["t"], te["fim"]
    dig = min(1.2, (t1 - t0) * 0.5) / max(len(texto), 1)
    for k in range(1, len(texto) + 1):
        fim_k = t0 + k * dig if k < len(texto) else t1
        linhas.append(f"Dialogue: 3,{ts(t0 + (k - 1) * dig)},{ts(fim_k)},Term,,0,0,0,,> {texto[:k]}▌")

# Cabeçalho do arquivo ASS: resolução e ESTILOS (fonte, tamanho, cores em &HAABBGGRR, borda, alinhamento, margens).
# Alignment: 2 = embaixo no centro, 8 = em cima no centro, 9 = canto superior direito, 7 = superior esquerdo.
# BorderStyle 3 = caixa opaca atrás do texto (usado nos selos, contador e terminal).
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,{FONTE},{LEGENDA_TAM},{AMARELO},{AMARELO},{PRETO},&H80000000,1,0,0,0,100,100,0,0,1,9,4,2,60,60,560,1
Style: Rot,{FONTE},{ROTULO_TAM},{AMARELO},{AMARELO},{PRETO},&H80000000,1,0,0,0,100,100,0,0,1,8,4,8,60,60,360,1
Style: Chip,{FONTE},52,&H00222222,&H00222222,&H00FFFFFF,&H00FFFFFF,1,0,0,0,100,100,0,0,3,14,0,8,60,60,520,1
Style: Cont,{FONTE},44,&H00222222,&H00222222,&H00F2F2F2,&H00F2F2F2,1,0,0,0,100,100,0,0,3,12,0,9,60,60,150,1
Style: Term,Consolas,50,&H00F0F0F0,&H00F0F0F0,&H00281E1E,&H00281E1E,0,0,0,0,100,100,0,0,3,24,0,7,70,70,200,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(linhas) + "\n"
open("legenda.ass", "w", encoding="utf-8").write(ass)
print("legenda ok")

# ---------- 4) música ----------
def faixas(pasta):
    """Lista os arquivos de áudio de uma pasta (ignora a assinatura)."""
    if not pasta or not os.path.isdir(pasta):
        return []
    return sorted(os.path.join(pasta, x) for x in os.listdir(pasta)
                  if x.lower().endswith((".mp3", ".wav", ".m4a", ".ogg")) and not x.lower().startswith("assinatura"))


pasta_m = achar("musica")
clima = r.get("clima", "curiosidade")
opcoes = faixas(os.path.join(pasta_m, clima)) if pasta_m else []
opcoes = opcoes or faixas(pasta_m)
# mesma faixa para o mesmo vídeo; vídeos diferentes alternam entre as faixas do clima
# sum(map(ord, titulo)) = soma dos códigos das letras do título -> número fixo para cada título (escolha "aleatória" mas estável)
musica = opcoes[sum(map(ord, r.get("titulo", ""))) % len(opcoes)] if opcoes else None
print("clima:", clima)
print("música:", os.path.basename(musica) if musica else "nenhuma")

# ---------- 5) junção ----------
# Monta a linha de comando do ffmpeg como LISTA de argumentos (evita problema com espaços nos caminhos).
# Entradas: [0] = vídeo mudo, [1] = narração, [2] = música (em loop).
cmd = ["ffmpeg", "-y", "-loglevel", "warning", "-i", "video_mudo.mp4", "-i", "narracao.wav"]
pasta_f = achar("fontes")
sub = "subtitles=legenda.ass"
if pasta_f:
    sub += ":fontsdir=" + os.path.relpath(pasta_f, aqui).replace("\\", "/")
# filter_complex = "grafo" de filtros do ffmpeg. [0:v] = vídeo da entrada 0; [v], [a] = saídas com nome.
grao = f"noise=alls={GRAO}:allf=u," if GRAO else ""          # u = ruído uniforme; vem ANTES da legenda (letras ficam nítidas)
filtro = f"[0:v]scale=1080:1920:flags=lanczos,{grao}{sub}[v];"   # amplia de 720x1280 para 1080x1920, granulado e legenda
if musica:
    cmd += ["-stream_loop", "-1", "-i", musica]
    # ducking: a voz é duplicada; uma cópia ([chave]) controla um compressor que ABAIXA a música enquanto há fala
    filtro += (f"[1:a]asplit=2[voz][chave];"
               f"[2:a]volume={VOL_MUSICA},afade=t=out:st={total - 2:.2f}:d=2[m];"
               "[m][chave]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=350[mduck];"
               "[voz][mduck]amix=inputs=2:duration=first:normalize=0[a]")
else:
    filtro += "[1:a]anull[a]"
cmd += ["-filter_complex", filtro, "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "final.mp4"]
subprocess.run(cmd, check=True)                               # executa e espera; erro no ffmpeg = exceção
print("\nPRONTO: final.mp4")

# Guarda uma cópia para o compilado do mês (pc/compilado.py), FORA do OneDrive (Vídeos\OMiolo\AAAA-MM),
# porque a limpeza (git clean) apaga o final.mp4 da pasta do vídeo e o OneDrive gratuito tem pouco espaço.
import shutil                                                  # cópia de arquivos (File.Copy)
pasta_video = os.path.basename(aqui)                           # ex.: 2026-11-24_apagao-rede
if re.match(r"\d{4}-\d{2}-\d{2}_", pasta_video):
    guarda = os.path.join(os.path.expanduser("~"), "Videos", "OMiolo", pasta_video[:7])   # ~ = a pasta do seu usuário
    os.makedirs(guarda, exist_ok=True)
    shutil.copy2("final.mp4", os.path.join(guarda, pasta_video + ".mp4"))
    print(f"cópia para o compilado: {guarda}")
