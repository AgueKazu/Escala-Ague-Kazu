"""Gera o PDF de impressão a partir da escala JÁ PRONTA no Excel (não monta a escala de novo).

Uso (na raiz do projeto):
    python3 ferramentas/escala-5x2/imprimir.py            (todos os setores)
    python3 ferramentas/escala-5x2/imprimir.py Cozinha    (só um setor)

Esconde Edna e Moura e mostra só os calendários (um setor e mês por página A4 paisagem).
"""

import os
import shutil
import subprocess
import sys
import tempfile

import openpyxl

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from exportar_excel import MESES, R0, R_NOME, nome_aba  # noqa: E402
from exportar_word import gerar_word  # noqa: E402
from modelo import N, SETORES  # noqa: E402

PASTA = os.path.normpath(os.path.join(AQUI, "..", "..", "escalas", "2026-12_2027-01"))
ORIGEM = os.path.join(PASTA, "escala-5x2-dez2026-jan2027.xlsx")
DESTINO = os.path.join(PASTA, "escala-5x2-dez2026-jan2027-impressao.pdf")
OCULTAR = {"Cozinha:Edna", "Cozinha:Moura"}


def ler_escala():
    wb = openpyxl.load_workbook(ORIGEM)
    escala = {}
    for setor, pessoas in SETORES:
        escala[setor] = {p: [None] * N for p in pessoas}
        for mes in (12, 1):
            ws = wb[nome_aba(setor, mes)]
            colunas = {ws.cell(row=R_NOME, column=c).value: c for c in range(1, 40)}
            for p in pessoas:
                for k, i in enumerate(MESES[mes][2]):
                    escala[setor][p][i] = ws.cell(row=R0 + k, column=colunas[p.nome]).value
    return escala


def main():
    escala = ler_escala()
    setores, destino = SETORES, DESTINO
    if len(sys.argv) > 1:
        setores = [(s, ps) for s, ps in SETORES if s.lower() == sys.argv[1].lower()]
        if not setores:
            sys.exit("Setor não encontrado. Use: " + ", ".join(s for s, _ in SETORES))
        destino = DESTINO.replace("-impressao.pdf", f"-{setores[0][0].lower()}.pdf")
    with tempfile.TemporaryDirectory() as tmp:
        docx = os.path.join(tmp, "escala-5x2-dez2026-jan2027-impressao.docx")
        gerar_word(docx, escala, setores, ocultar=OCULTAR, simples=True)
        soffice = shutil.which("soffice") or shutil.which("libreoffice")
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", tmp, docx],
                       check=True, capture_output=True)
        shutil.copy(docx[:-5] + ".pdf", destino)
    print("PDF de impressão:", destino)


if __name__ == "__main__":
    main()
