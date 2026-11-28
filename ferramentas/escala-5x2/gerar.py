"""Gera a escala 5x2 (30/11/2026 a 31/01/2027) em Excel, Word e PDF.

Uso (na raiz do projeto):
    python3 ferramentas/escala-5x2/gerar.py

Os arquivos saem em escalas/2026-12_2027-01/.
Precisa de Python 3 com openpyxl e python-docx; o PDF usa o LibreOffice (soffice).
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
from siglas import converter  # noqa: E402

PASTA = os.path.join(AQUI, "..", "..", "escalas", "2026-12_2027-01")
NOME = "escala-5x2-dez2026-jan2027"

# Por que cada exceção restante não tem solução (conflito entre as próprias regras)
MOTIVOS = {
    ("Cozinha", "Máximo de 2 da manhã de folga"):
        "Conflito entre regras: Edna folga todo sábado e domingo e Moura toda segunda e terça. "
        "Aos domingos só cabe mais 1 da manhã de folga além da Edna, e 5 homens da manhã precisam "
        "de um domingo por mês. Pela ordem de prioridade, o domingo de folga (item 6) vem antes "
        "do limite de folgas simultâneas (item 8).",
    ("Cozinha", "Domingos de folga (Dez)"):
        "Moura já folga segunda e terça (ausências fixas); um domingo de folga daria 3 folgas na "
        "semana, o que fere o limite de folgas semanais (prioridade 4). Decidir se Moura troca uma "
        "das ausências por um domingo.",
    ("Salão", "Mínimo de 5 no salão"):
        "Em dezembro há 4 domingos para 9 folgas de domingo no salão (Elaine e Sivanilda 2 cada, "
        "os 5 homens 1 cada): pelo menos um domingo fica com 4.",
}

# Pontos que as regras deixaram em aberto (seção 9 do pedido) e como foram tratados
PREMISSAS = [
    "Domingo 03/01: o restaurante abre e NÃO é folga coletiva. Quem folgar nesse dia tem a folga contada "
    "como domingo de folga de janeiro (3ª folga da semana, exceção prevista nas regras).",
    "Domingos fixos de janeiro mantidos (Rafael e Vinicius do bar, Diogo, Allan, Rafael e Miro da cozinha: "
    "17/01 ou 24/01), porque 03/01 não é coletivo.",
    "Semana do Réveillon (28/12 a 03/01): 31/12 e 02/01 são as duas folgas semanais de todos; 01/01 fechado.",
    "Rafael e Vinicius do bar são pessoas diferentes de Rafael e Vinicius da cozinha (total de 29 colaboradores). "
    "Se forem as mesmas pessoas, a escala precisa ser refeita.",
    "Edna: as ausências de sábado e domingo são as suas duas folgas semanais (sem meta de domingo).",
    "Moura: as ausências de segunda e terça são as suas duas folgas semanais e não contam como folgas seguidas. "
    "Não sobra folga para um domingo: aparece como pendência para decisão.",
    "A dobra começa às 11:45: no bar, sushi, pia e cozinha o período das 08:00 às 11:45 fica sem quem folgou. "
    "Os dias aparecem nas colunas de controle.",
    "Horário da noite: 5 jornadas somam 41h30, e as da manhã, 42h. As horas são calculadas por sigla.",
    "Domingo: adotado intervalo de 1h (8h24 trabalhadas). Para mudar, troque as horas da sigla DOM na tabela acima.",
    "Refeitório: substituto(a) de Joelma ainda não definido. A coluna 'Cobertura do refeitório' mostra os dias.",
    "Salão: Candidato considerado integrante ativo. No domingo, quem trabalha conta para almoço e jantar. "
    "Juliana conta só no almoço.",
    "Pia: Daniel trabalha no horário da noite (N) e vira CM ou CN quando cobre Ilma ou Claudia. "
    "Se as duas folgarem no mesmo dia, ele faz dobra (D).",
    "Cozinha: quando alguém da manhã folga, um colaborador da noite faz dobra, e vice-versa, só o necessário "
    "para atingir 7 + 6. Domingo é turno único, sem dobra.",
]


def main():
    os.makedirs(PASTA, exist_ok=True)
    print("Montando a escala (leva cerca de 2 minutos)...")
    escala, pontos = montar_escala()
    print("Pontuação de problemas por setor:", pontos)

    ocorrencias = conferir(escala)
    for o in ocorrencias:
        motivo = MOTIVOS.get((o["setor"], o["regra"]))
        if o["tipo"] == "Exceção" and motivo:
            o["detalhe"] = f"{o['detalhe']} {motivo}"
    resumo = collections.Counter(o["tipo"] for o in ocorrencias)
    print("Conferência:", dict(resumo))

    setores = [(s, list(escala[s].keys())) for s, _ in SETORES]
    siglas = converter(escala)
    xlsx = os.path.join(PASTA, NOME + ".xlsx")
    docx = os.path.join(PASTA, NOME + ".docx")
    abas = gerar_excel(xlsx, siglas, setores, ocorrencias, PREMISSAS)
    gerar_word(docx, siglas)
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
