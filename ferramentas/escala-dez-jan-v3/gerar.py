"""Gera a escala 5x2 de dezembro/2026 e janeiro/2027 em Excel e Word.

    python3 ferramentas/escala-dez-jan-v3/gerar.py            usa a escala já calculada (escala.json)
    python3 ferramentas/escala-dez-jan-v3/gerar.py --recalcular   monta de novo (só o trecho RECALCULAR de modelo.py)
"""

import json
import os
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from conferencia import conferir  # noqa: E402
from exportar_excel import MESES, gerar_excel  # noqa: E402
from exportar_word import gerar_calendario, gerar_word  # noqa: E402
from modelo import SETORES, TODOS, Setor  # noqa: E402

PASTA = os.path.join(AQUI, "..", "..", "escalas", "2026-12_2027-01-v3")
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
    gerar_arquivos(escala, "escala-5x2-janeiro-2027", MESES[1:], os.path.join(PASTA, "so-janeiro"), ocultar=("Edna",), totais=False)
    cal = [Setor(s.nome, [p for p in s.pessoas if p.nome != "Edna"], []) for s in SETORES]
    gerar_calendario(os.path.join(PASTA, "so-janeiro", "calendario-janeiro-2027.docx"), escala, cal, *MESES[1])


# Como fica cada frase quando Edna não aparece no arquivo ("" = tira a frase)
SEM_EDNA = [
    ("Rony, Jair e Edna não dobram", "Rony e Jair não dobram"),
    (" Edna não vem nos fins de semana.", ""),
    (" (Edna, o fim de semana)", ""),
]


def esconder(textos, ocultar):
    saida = []
    for t in textos:
        for a, b in SEM_EDNA if ocultar else ():
            t = t.replace(a, b)
        if not any(n in t for n in ocultar):
            saida.append(t)
    return saida


def gerar_arquivos(escala, nome, meses, pasta, ocultar=(), totais=True):
    """ocultar: pessoas que trabalham e contam na equipe do dia, mas não aparecem no arquivo."""
    atencao = conferir(escala, [m[0].month for _, m in meses])
    atencao = {s: esconder(ls, ocultar) for s, ls in atencao.items()}
    todos = [Setor(s.nome, [p for p in s.pessoas if p.nome not in ocultar], esconder(s.regras, ocultar), totais) for s in SETORES]
    os.makedirs(os.path.join(pasta, "por-setor"), exist_ok=True)
    for base, setores in [(nome, todos)] + [(f"por-setor/{nome}-{_arquivo(s.nome)}", [s]) for s in todos]:
        base = os.path.join(pasta, base)
        gerar_excel(base + ".xlsx", escala, atencao, setores, meses)
        gerar_word(base + ".docx", escala, atencao, setores, meses)
    print("Arquivos em", os.path.normpath(pasta))


def _arquivo(nome):
    return unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()


if __name__ == "__main__":
    main()
