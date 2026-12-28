"""Ajudante dos workflows do GitHub Actions (.github/workflows/posta.yml e metricas.yml).

No PC você NÃO usa este arquivo. Ele existe porque, no Actions, não há pc/segredos.json nem pc/token_*.json:
os conteúdos ficam nos Secrets do repositório (criptografados) e chegam aqui como variáveis de ambiente.

Uso (só dentro do workflow):
    python pc/ci.py escrever                  Secrets -> pc/segredos.json, pc/token_*.json
    python pc/ci.py guardar                   token renovado nesta execução -> volta para o Secret (precisa do GH_PAT)
    python pc/ci.py conferir <pasta> <redes>  sai com erro se alguma rede ficou sem post no pc/postados.json
    python pc/ci.py postou_hoje <arq> <data>  imprime "sim" se algum vídeo saiu nessa data (regra de 1 por dia)
    python pc/ci.py links <pasta>             lista os links do vídeo, em Markdown, para o resumo do workflow
"""
# ---------------------------------------------------------------------------------------------
# POR QUE "GUARDAR"
# Alguns tokens mudam a cada uso: o meta.py renova o token do Instagram (vale 60 dias) e o tiktok.py
# renova o do TikTok (vale 24 h, com refresh). No PC, o arquivo novo fica salvo e pronto. No Actions,
# a máquina é apagada no fim; se o token novo não voltar para o Secret, a próxima execução usa o velho.
# Para gravar um Secret, o workflow precisa de um token pessoal do GitHub (Secret GH_PAT) com a
# permissão "Secrets: Read and write" só neste repositório. Sem ele, avisamos e seguimos.
#
# PARA QUEM VEM DO C#
#   os.environ.get('X')  ~ Environment.GetEnvironmentVariable("X") (devolve None se não existir)
#   hashlib.sha256(...)  ~ SHA256.HashData(...): serve para saber se o arquivo mudou sem guardar o conteúdo
# ---------------------------------------------------------------------------------------------
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

PC = Path(__file__).resolve().parent
ANTES = Path('/tmp/omiolo_hashes.json')   # fora do repositório: some com a máquina do Actions

# Secret do GitHub -> arquivo que os scripts do PC já sabem ler. "guardar" = muda sozinho e precisa voltar ao Secret.
ARQUIVOS = {
    'SEGREDOS_JSON':       ('segredos.json', True),             # token do Instagram é renovado a cada execução
    'TOKEN_YOUTUBE':       ('token_youtube.json', False),       # métricas (o refresh token não muda)
    'TOKEN_YOUTUBE_POSTA': ('token_youtube_posta.json', False),  # postagem
    'TOKEN_TIKTOK':        ('token_tiktok.json', True),         # renovado a cada 24 h
}


def _hash(texto):
    return hashlib.sha256(texto.encode('utf-8')).hexdigest()


def escrever():
    """Cria os arquivos a partir dos Secrets e anota o hash de cada um, para o 'guardar' saber o que mudou."""
    hashes = {}
    for secret, (nome, _) in ARQUIVOS.items():
        if secret not in os.environ:          # este workflow não usa esse Secret
            continue
        valor = os.environ[secret].strip()
        if not valor:
            print(f'  {secret}: não cadastrado nos Secrets (a rede que depende dele vai dar erro)')
            continue
        valor = valor.lstrip('\ufeff')       # BOM que o Windows às vezes põe no começo do texto
        try:                                  # confere o formato sem imprimir o conteúdo
            chaves = len(json.loads(valor))
            situacao = f'JSON ok, {chaves} campos'
        except ValueError:
            situacao = f'NÃO é JSON válido ({len(valor)} caracteres): copie o arquivo de novo para o Secret'
        (PC / nome).write_text(valor, encoding='utf-8')
        hashes[secret] = _hash(valor)
        print(f'  {secret} -> pc/{nome} ({situacao})')
    ANTES.write_text(json.dumps(hashes), encoding='utf-8')


def guardar():
    """Devolve ao Secret os arquivos que mudaram nesta execução (nunca imprime o conteúdo)."""
    antes = json.loads(ANTES.read_text(encoding='utf-8')) if ANTES.exists() else {}
    for secret, (nome, muda) in ARQUIVOS.items():
        arq = PC / nome
        if not muda or not arq.exists():
            continue
        texto = arq.read_text(encoding='utf-8').strip()
        if _hash(texto) == antes.get(secret):
            continue
        if not os.environ.get('GH_TOKEN'):
            print(f'  {secret} mudou, mas falta o Secret GH_PAT para gravar. Ele vale até vencer; depois, cadastre de novo.')
            continue
        # gh secret set lê o valor da entrada padrão (stdin), assim ele não aparece na linha de comando nem no log
        r = subprocess.run(['gh', 'secret', 'set', secret, '--repo', os.environ['GITHUB_REPOSITORY']],
                           input=texto, text=True, capture_output=True)
        print(f'  {secret}: ' + ('atualizado' if r.returncode == 0 else f'ERRO ao gravar ({r.stderr.strip()[:200]})'))


def conferir(pasta, redes):
    """Sai com código 1 (falha no Actions) se faltar alguma rede: assim a fila não é apagada e dá para repetir."""
    arq = PC / 'postados.json'
    feito = json.loads(arq.read_text(encoding='utf-8')).get(pasta, {}) if arq.exists() else {}
    faltam = [r for r in redes.split(',') if r and r not in feito]
    for r in redes.split(','):
        if r in feito:
            print(f'  {r:<10} OK  {feito[r].get("url", "")}')
    if faltam:
        print(f'  faltou: {", ".join(faltam)}')
        sys.exit(1)


def postou_hoje(arq, data):
    """'sim' se algum post do postados.json tem "quando" começando com a data (AAAA-MM-DD)."""
    p = Path(arq)
    todos = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    # any(...) = LINQ .Any(): percorre vídeo -> rede -> registro
    saiu = any(str(r.get('quando', '')).startswith(data) for redes in todos.values() for r in redes.values())
    print('sim' if saiu else 'nao')


def links(pasta):
    arq = PC / 'postados.json'
    feito = json.loads(arq.read_text(encoding='utf-8')).get(pasta, {}) if arq.exists() else {}
    for rede, r in feito.items():
        print(f'- **{rede}**: {r.get("url", "")}')


if __name__ == '__main__':
    acao = sys.argv[1] if len(sys.argv) > 1 else ''
    if acao == 'escrever':
        escrever()
    elif acao == 'guardar':
        guardar()
    elif acao == 'postou_hoje' and len(sys.argv) == 4:
        postou_hoje(sys.argv[2], sys.argv[3])
    elif acao == 'links' and len(sys.argv) == 3:
        links(sys.argv[2])
    elif acao == 'conferir' and len(sys.argv) == 4:
        conferir(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
