"""Gera a escala 5x2 de dezembro/2026 e janeiro/2027 em Excel e Word.

    python3 ferramentas/escala-dez-jan-v2/gerar.py            usa a escala já calculada (escala.json)
    python3 ferramentas/escala-dez-jan-v2/gerar.py --recalcular   monta de novo (só o trecho RECALCULAR de modelo.py)
"""

import json
import os
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from conferencia import conferir  # noqa: E402
from exportar_excel import MESES, gerar_excel  # noqa: E402
from exportar_word import gerar_word  # noqa: E402
from modelo import SETORES, TODOS  # noqa: E402

PASTA = os.path.join(AQUI, "..", "..", "escalas", "2026-12_2027-01-v2")
NOME = "escala-5x2-dezembro-2026-janeiro-2027"
SALVA = os.path.join(AQUI, "escala.json")


def ler():
    with open(SALVA) as arq:
        return {s: {n: dict(zip(TODOS, v)) for n, v in e.items()} for s, e in json.load(arq).items()}


def main():
    if "--recalcular" in sys.argv or not os.path.exists(SALVA):
        from otimizador import montar_escala
        escala = montar_escala(ler() if os.path.exists(SALVA) else None)
        with open(SALVA, "w") as arq:  # um caractere por dia, a partir de 30/11/2026
            json.dump({s: {n: "".join(v[x] for x in TODOS) for n, v in e.items()} for s, e in escala.items()},
                      arq, ensure_ascii=False, indent=1)
    escala = ler()
    gerar_arquivos(escala, NOME, MESES, PASTA)
    gerar_arquivos(escala, "escala-5x2-janeiro-2027", MESES[1:], os.path.join(PASTA, "so-janeiro"))


def gerar_arquivos(escala, nome, meses, pasta):
    atencao = conferir(escala, [m[0].month for _, m in meses])
    os.makedirs(os.path.join(pasta, "por-setor"), exist_ok=True)
    for base, setores in [(nome, SETORES)] + [(f"por-setor/{nome}-{_arquivo(s.nome)}", [s]) for s in SETORES]:
        base = os.path.join(pasta, base)
        gerar_excel(base + ".xlsx", escala, atencao, setores, meses)
        gerar_word(base + ".docx", escala, atencao, setores, meses)
    print("Arquivos em", os.path.normpath(pasta))


def _arquivo(nome):
    return unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()


if __name__ == "__main__":
    main()
