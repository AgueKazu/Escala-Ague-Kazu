"""Gera a escala 5x2 de janeiro/2027 por setor em Excel e Word.

Uso (na raiz do projeto):
    python3 ferramentas/escala-jan2027/gerar.py

Os arquivos saem em escalas/2027-01/ (todos os setores) e em escalas/2027-01/por-setor/ (um Excel e um Word por setor).
Precisa de Python 3 com ortools, openpyxl e python-docx (pip install ortools openpyxl python-docx).
"""

import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from conferencia import conferir  # noqa: E402
from exportar import gerar_excel, gerar_word  # noqa: E402
from modelo import SETORES  # noqa: E402
from otimizador import montar_escala  # noqa: E402

PASTA = os.path.join(AQUI, "..", "..", "escalas", "2027-01")
NOME = "escala-5x2-janeiro-2027"


def main():
    os.makedirs(PASTA, exist_ok=True)
    print("Montando a escala...")
    escala, pontos, status = montar_escala()
    print(f"Resultado do otimizador: {status} (penalidade {pontos:.0f})")
    ok, exc = conferir(escala)
    from conferencia import contagens
    c = dict(contagens(escala)["Cozinha"])
    print("Cozinha manhã/noite por dia:", {d: (c["Manhã (meta 7)"][d], c["Noite (meta 6)"][d]) for d in c["Manhã (meta 7)"]})
    print(f"Pontos de atenção: {len(exc)}")
    for t in exc:
        print("  -", t)
    gerar_excel(os.path.join(PASTA, NOME + ".xlsx"), escala, ok, exc)
    gerar_word(os.path.join(PASTA, NOME + ".docx"), escala, ok, exc)
    # Um Excel e um Word para cada setor, em arquivos separados
    pasta_setores = os.path.join(PASTA, "por-setor")
    os.makedirs(pasta_setores, exist_ok=True)
    for s in SETORES:
        base = os.path.join(pasta_setores, f"{NOME}-{_arquivo(s.nome)}")
        gerar_excel(base + ".xlsx", escala, ok, exc, [s])
        gerar_word(base + ".docx", escala, ok, exc, [s])
    print("Excel e Word gerados em", os.path.normpath(PASTA), "(geral e por setor)")


def _arquivo(nome):
    """Nome do setor sem acento e em minúsculas, para o nome do arquivo."""
    import unicodedata
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return sem_acento.lower().replace(" ", "-")


if __name__ == "__main__":
    main()
