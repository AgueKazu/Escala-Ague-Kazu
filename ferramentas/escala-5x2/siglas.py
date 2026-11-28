"""Converte os códigos internos do otimizador nas siglas impressas na escala.

Códigos internos: T (trabalho), F (folga), X (fechado), B (dobra),
D (domingo trabalhado), M (Daniel cobrindo a manhã na Pia).

Siglas da escala: M, N, S, D, DOM, CM, CN, F, FE.
"""

from modelo import DIAS, dia_aberto, eh_domingo

# Sigla, descrição, horário, intervalo, horas trabalhadas (decimal), cor
SIGLAS = [
    ("M", "Manhã", "08:00–17:24", "1h", 8.4, "FFFFFF"),
    ("N", "Noite", "13:30–22:48", "1h", 8.3, "FFFFFF"),
    ("S", "Salão", "11:30–21:54", "2h", 8.4, "FFFFFF"),
    ("D", "Dobra", "11:45–23:00", "2h", 9.25, "FFB25B"),
    ("DOM", "Domingo (horário especial)", "10:30–19:54", "1h (a confirmar)", 8.4, "F9C6DD"),
    ("CM", "Cobertura do turno da manhã", "08:00–17:24", "1h", 8.4, "BDD7EE"),
    ("CN", "Cobertura do turno da noite", "13:30–22:48", "1h", 8.3, "BDD7EE"),
    ("F", "Folga", "—", "—", 0, "FF7B7B"),
    ("FE", "Restaurante fechado (não conta como folga)", "—", "—", 0, "8FD18F"),
]
TRABALHO = ["M", "N", "S", "D", "DOM", "CM", "CN"]
NORMAL = {"manha": "M", "noite": "N", "salao": "S", "cobertura": "N"}


def converter(escala):
    """{setor: {pessoa: [códigos]}} -> {setor: {pessoa: [siglas]}}"""
    saida = {}
    for setor, pessoas in escala.items():
        saida[setor] = {}
        for p, cods in pessoas.items():
            lista = []
            for i, c in enumerate(cods):
                if c == "X":
                    lista.append("FE")
                elif c == "F":
                    lista.append("F")
                elif c == "D":
                    lista.append("DOM")
                elif c == "B":
                    lista.append("D")
                elif c == "M":
                    lista.append("CM")
                else:
                    lista.append(NORMAL[p.turno])
            saida[setor][p] = lista
    # Pia: Daniel cobrindo a noite quando Claudia folga
    pia = list(escala["Pia"])
    claudia, daniel = pia[1], pia[2]
    for i in range(len(DIAS)):
        if (dia_aberto(i) and not eh_domingo(i) and escala["Pia"][claudia][i] == "F"
                and saida["Pia"][daniel][i] == "N"):
            saida["Pia"][daniel][i] = "CN"
    return saida
