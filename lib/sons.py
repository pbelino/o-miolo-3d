"""Efeitos sonoros e assinatura do O Miolo, sintetizados (sem licença de terceiros).

Uso: python3 lib/sons.py   -> grava assets/sons/<nome>.wav
Para um som novo: crie a função, registre em SONS e rode de novo; o monta.py passa a usar o .wav.
"""
# ---------------------------------------------------------------------------------------------
# COMO LER ESTE ARQUIVO (para quem vem do C#/.NET)
# - Um arquivo .py é um "módulo": algo como uma classe estática do C# com métodos e campos públicos.
#   Outros arquivos usam com `import sons` ou `from sons import SONS`.
# - Não há chaves { }: o bloco de código é definido pela INDENTAÇÃO (4 espaços).
# - Não há tipos declarados: `x = 3` cria a variável (como `var x = 3;`).
# - `def nome(a, b=2):` declara uma função; `b=2` é parâmetro opcional (como `int b = 2` no C#).
# - O texto entre """ """ logo abaixo de um def é a "docstring": a documentação (como /// <summary>).
#
# O QUE O ARQUIVO FAZ
# Som digital é uma lista de números (amostras) entre -1 e 1. Tocando 48.000 amostras por segundo
# (SR), essa lista vira som. Aqui criamos essas listas com matemática (senos e ruído), em vez de
# baixar efeitos da internet — por isso não há problema de direitos autorais.
# ---------------------------------------------------------------------------------------------

import os            # funções do sistema operacional (caminhos, pastas) ~ System.IO
import numpy as np   # NumPy: biblioteca de arrays numéricos rápidos. "np" é um apelido (alias), como `using np = ...`

SR = 48000           # sample rate: amostras por segundo (qualidade de áudio de vídeo). Constante por convenção (MAIÚSCULAS)
_rng = np.random.default_rng(3)   # gerador de números aleatórios com semente fixa (3) -> sempre o mesmo "ruído".
                                  # O "_" no começo do nome indica "privado" (só convenção; o Python não bloqueia).


def env(n, ataque=0.005, queda=8.0):
    """Envelope de volume: sobe rápido (ataque) e depois cai exponencialmente (queda)."""
    t = np.arange(n) / SR   # np.arange(n) = array [0, 1, 2, ..., n-1]; dividir por SR converte para segundos.
                            # Operações em arrays do NumPy valem para TODOS os elementos de uma vez (sem for).
    return np.minimum(t / ataque, 1.0) * np.exp(-queda * t)   # rampa de 0 a 1 multiplicada por uma curva que decai


def tom(f0, f1, dur, queda=8.0, forma="sin"):
    """Um tom que vai da frequência f0 até f1 (em Hz) durante `dur` segundos.
    forma="sin" = som suave (seno); qualquer outro valor = onda quadrada (som mais "metálico")."""
    n = int(dur * SR); fr = np.linspace(f0, f1, n)   # `;` permite 2 comandos na mesma linha (pouco usado em Python)
                                                     # np.linspace(a, b, n) = n valores igualmente espaçados de a até b
    fase = 2 * np.pi * np.cumsum(fr) / SR            # cumsum = soma acumulada; dá a "posição" da onda a cada amostra
    w = np.sin(fase) if forma == "sin" else np.sign(np.sin(fase)) * 0.6   # if/else em uma linha = operador ternário ?: do C#
    return (w * env(n, queda=queda)).astype(np.float32)   # chamada com argumento nomeado (queda=...), igual ao C#.
                                                          # astype(float32) converte o tipo do array (como um cast)


def ruido(dur, suave=40, queda=6.0, subida=False):
    """Ruído (chiado) suavizado: base para whoosh e impactos.
    subida=True faz o volume subir e descer (formato de "vento passando")."""
    n = int(dur * SR); x = _rng.standard_normal(n)   # n números aleatórios
    x = np.convolve(x, np.ones(suave * 2) / (suave * 2), mode="same")   # média móvel: tira o agudo, deixa o chiado "abafado"
    t = np.arange(n) / n                              # de 0 a 1 ao longo da duração
    e = np.sin(np.pi * t) if subida else np.exp(-queda * t * dur)   # envelope: "lombada" ou queda
    return (x * e * 3).astype(np.float32)


def mix(*ondas):
    """Soma vários sons (tocam juntos). `*ondas` = quantidade variável de argumentos (como `params float[][]` no C#)."""
    n = max(len(o) for o in ondas); out = np.zeros(n, np.float32)   # `len(o) for o in ondas` = "generator", parecido com LINQ .Select
    for o in ondas:                   # foreach (var o in ondas)
        out[:len(o)] += o             # out[:k] = "fatia" (slice) com os primeiros k elementos; soma elemento a elemento
    return out


def seq(*partes, pausa=0.0):
    """Toca os sons um depois do outro, com uma pausa entre eles."""
    out = []                          # lista vazia (List<T>)
    for p in partes:
        out += [p, np.zeros(int(pausa * SR), np.float32)]   # += em lista = AddRange
    return np.concatenate(out)        # junta tudo num array só


def moeda():
    """Som de uma moeda: dois tons agudos misturados."""
    return mix(0.6 * tom(2100, 2100, 0.3, 14), 0.4 * tom(2750, 2750, 0.3, 18))   # multiplicar o array = mudar o volume


def moedas():
    """Várias moedas caindo em sequência, cada uma um pouco mais baixa."""
    out = np.zeros(int(1.0 * SR), np.float32)                       # 1 segundo de silêncio
    for k, t in enumerate((0.0, 0.08, 0.19, 0.27, 0.4, 0.52)):      # enumerate dá (índice, valor), como um for com i
        m = moeda() * (0.8 - k * 0.07); i = int(t * SR)             # i = posição (em amostras) onde a moeda começa
        out[i:i + len(m)] += m[: len(out) - i]                      # cola a moeda nessa posição (cortando o que passar do fim)
    return out


def assinatura():
    """marca sonora do perfil: whoosh curto + três notas subindo (sempre igual)"""
    out = 0.5 * ruido(0.35, 25, subida=True)
    for k, fq in enumerate((523, 659, 988)):                        # notas Dó, Mi e Si (em Hz)
        n = mix(tom(fq, fq, 0.32, 7), 0.3 * tom(fq * 2, fq * 2, 0.32, 10))   # nota + a mesma uma oitava acima (mais brilho)
        out = mix(out, np.concatenate([np.zeros(int((0.18 + k * 0.12) * SR), np.float32), n]))   # atrasa cada nota um pouco
    return out


# Dicionário nome -> função que gera o som (Dictionary<string, Func<float[]>> no C#).
# `lambda: ...` é uma função anônima sem parâmetros, como `() => ...` no C#.
# O monta.py usa estes NOMES nos efeitos gravados no roteiro.json (ex.: "pop", "whoosh").
SONS = {
    "pop": lambda: tom(380, 950, 0.1, 30),
    "sobe": lambda: 0.7 * tom(180, 520, 0.35, 5),
    "whoosh": lambda: 0.8 * ruido(0.45, 25, subida=True),
    "thud": lambda: mix(tom(90, 50, 0.35, 10), 0.3 * ruido(0.05, 5, 60)),
    "clunk": lambda: mix(0.8 * tom(220, 160, 0.15, 25, "sq"), 0.4 * ruido(0.06, 4, 50)),
    "alerta": lambda: seq(tom(880, 880, 0.13, 6), tom(660, 660, 0.13, 6), pausa=0.05),
    "ding": lambda: tom(1320, 1320, 0.45, 7),
    "moeda": moeda,          # sem parênteses = passa a FUNÇÃO (como um delegate), não o resultado
    "moedas": moedas,
    "assinatura": assinatura,
}

# Texto que vai para o catálogo (assets/catalogo.md), para saber quando usar cada som.
DESCRICAO = {
    "pop": "objeto surgindo (padrão de surgir())",
    "sobe": "algo subindo do chão / crescendo",
    "whoosh": "troca de plano de câmera",
    "thud": "objeto pesado pousando (cofre, caixa)",
    "clunk": "trava, cadeado, encaixe mecânico",
    "alerta": "perigo, invasão, erro",
    "ding": "conexão, sinal, ideia",
    "moeda": "uma moeda / um pagamento",
    "moedas": "várias moedas / dinheiro em movimento",
    "assinatura": "marca sonora do perfil (início de todo vídeo)",
}

# Este bloco só roda quando o arquivo é executado direto (python3 lib/sons.py),
# e NÃO quando outro arquivo faz `import sons`. É o equivalente ao `static void Main()`.
if __name__ == "__main__":
    import soundfile as sf    # biblioteca que grava arquivos .wav (import dentro do if: só carrega se precisar)
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # __file__ = caminho deste arquivo; subir 2 pastas = raiz do repo
    pasta = os.path.join(raiz, "assets", "sons"); os.makedirs(pasta, exist_ok=True)   # Path.Combine + Directory.CreateDirectory
    for nome, gerar in SONS.items():                         # .items() = pares chave/valor (KeyValuePair)
        x = gerar(); x = x / (np.max(np.abs(x)) or 1) * 0.9  # normaliza: o pico fica em 90% do volume máximo
                                                             # `a or 1` = se a for 0, usa 1 (evita divisão por zero)
        sf.write(os.path.join(pasta, nome + ".wav"), x, SR, subtype="PCM_16")   # grava WAV 16 bits
        print("ok", nome)                                    # print = Console.WriteLine
