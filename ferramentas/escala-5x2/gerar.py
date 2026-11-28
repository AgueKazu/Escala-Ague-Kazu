"""Gera a escala 5x2 (30/11/2026 a 31/01/2027) em Excel, Word e PDF.

Uso (na raiz do projeto):
    pip install ortools openpyxl python-docx
    python3 ferramentas/escala-5x2/gerar.py

Os arquivos saem em escalas/2026-12_2027-01/. O PDF usa o LibreOffice (soffice).
"""

import collections
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from conferencia import conferir  # noqa: E402
from exportar_excel import gerar_excel  # noqa: E402
from exportar_word import gerar_word  # noqa: E402
from modelo import SETORES  # noqa: E402
from otimizador import montar_escala  # noqa: E402

PASTA = os.path.normpath(os.path.join(AQUI, "..", "..", "escalas", "2026-12_2027-01"))
NOME = "escala-5x2-dez2026-jan2027"


def main():
    os.makedirs(PASTA, exist_ok=True)
    print("Montando a escala (leva até 5 minutos)...")
    escala, info = montar_escala()
    for setor, (pontos, status) in info.items():
        print(f"  {setor}: {status}, pontuação de problemas {pontos:.0f}")
    ocorrencias = conferir(escala)
    print("Conferência:", dict(collections.Counter(o["tipo"] for o in ocorrencias)))

    setores = [(s, ps) for s, ps in SETORES]
    xlsx = os.path.join(PASTA, NOME + ".xlsx")
    docx = os.path.join(PASTA, NOME + ".docx")
    abas = gerar_excel(xlsx, escala, setores, ocorrencias)
    gerar_word(docx, escala, setores)
    print(f"Excel: {abas} abas · Word gerado")

    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", PASTA, docx],
                       check=True, capture_output=True)
        print("PDF gerado")
    else:
        print("LibreOffice não encontrado: PDF não gerado")


if __name__ == "__main__":
    main()
