"""Equipe, datas e regras da escala 5x2 de dezembro/2026 e janeiro/2027, por setor.

Tudo o que é regra da casa fica neste arquivo.
"""

import datetime as dt
from dataclasses import dataclass

NOMES_DIA = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def d(dia, mes):
    return dt.date(2027 if mes == 1 else 2026, mes, dia)


UM = dt.timedelta(1)
ANTES = d(30, 11)  # segunda-feira: folga geral na escala publicada em novembro; conta na 1ª semana
DEZ = [d(x, 12) for x in range(1, 32)]
JAN = [d(x, 1) for x in range(1, 32)]
TODOS = [ANTES] + DEZ + JAN
FERIADOS = [d(25, 12), d(1, 1)]  # restaurante fechado, não conta como folga
GERAIS = [ANTES, d(2, 1), d(3, 1), d(27, 1)]  # folga de toda a equipe
SEMANAS = [TODOS[i:i + 7] for i in range(0, len(TODOS), 7)]  # segunda a domingo
SEMANA_VIRADA = SEMANAS[4]  # 28/12 a 03/01
# A escala já foi publicada: o --recalcular mantém dezembro e muda o mínimo de janeiro.
RECALCULAR = JAN
# Trocas pedidas pelo dono: (setor, pessoa, dia, folga?)
PEDIDOS = [
    ("Salão", "Adriano", d(4, 1), False), ("Salão", "Guilherme", d(4, 1), True),
    ("Cozinha", "Rafael", d(4, 1), False), ("Cozinha", "Chef", d(4, 1), True),
    ("Pia", "Claudia", d(4, 1), False), ("Pia", "Ilma", d(4, 1), True),
]
ABERTOS = [x for x in TODOS if x not in FERIADOS and x not in GERAIS]


def dom(x):
    return x.weekday() == 6


MANHA = ("08:00", "17:24", "1h")
NOITE = ("13:30", "22:48", "1h")
SALAO = ("11:30", "21:54", "2h")
DOMINGO = ("10:30", "19:54", "1h")
DOBRA_1145 = ("11:45", "23:00", "2h")
DOBRA_1130 = ("11:30", "23:00", "2h")


@dataclass
class Pessoa:
    nome: str
    horario: tuple
    dobra: tuple | None = None
    mulher: bool = False
    fds_livre: bool = False  # não trabalha sábado e domingo
    sem_dobra: tuple = ()  # dias da semana sem dobra (0 = segunda)
    folgas_fixas: tuple = ()
    obs: str = ""


@dataclass
class Setor:
    nome: str
    pessoas: list
    regras: list
    totais: bool = True  # mostra as colunas de total de folgas e dobras


SETORES = [
    Setor("Bar", [
        Pessoa("Rafael", MANHA, DOBRA_1145),
        Pessoa("Vinicius", NOITE, DOBRA_1145, folgas_fixas=(d(7, 12), d(14, 12)),
               obs="segunda-feira fixa de folga até 20/12"),
    ], [
        "Quando um folga, o outro faz a dobra; os dois nunca folgam no mesmo dia (menos 02, 03 e 27/01).",
        "Vinicius folga toda segunda-feira até 20/12 (07 e 14/12).",
        "Depois da dobra são 11 horas de descanso: no dia seguinte Rafael não entra às 08:00. Ele folga, dobra de novo ou, no domingo, entra às 10:30.",
    ]),
    Setor("Sushi", [
        Pessoa("Diogo", MANHA, DOBRA_1130),
        Pessoa("Allan", NOITE, DOBRA_1130),
    ], [
        "Quando um folga, o outro faz a dobra; os dois nunca folgam no mesmo dia (menos 02, 03 e 27/01).",
        "Depois da dobra são 11 horas de descanso: no dia seguinte Diogo não entra às 08:00. Ele folga, dobra de novo ou, no domingo, entra às 10:30.",
    ]),
    Setor("Salão", [
        Pessoa("Juliana", MANHA, mulher=True, obs="contada só no turno da manhã"),
        Pessoa("Elaine", SALAO, mulher=True, obs="não folga junto com Marcos"),
        Pessoa("Sivanilda", SALAO, mulher=True),
        Pessoa("Marcos", SALAO, obs="não folga junto com Elaine; evitar folga segunda e terça"),
        Pessoa("Adriano", SALAO, obs="não folga junto com Guilherme"),
        Pessoa("Guilherme", SALAO, obs="não folga junto com Adriano"),
        Pessoa("Jonatan", SALAO),
        Pessoa("Candidato", SALAO, obs="vaga em contratação"),
    ], [
        "Mínimo de 5 pessoas no turno das 11:30 às 21:54. Juliana não entra nessa conta, porque sai às 17:24; no domingo ela conta, porque o horário é único.",
        "Quando não dá para ter 5, o dia com menos gente fica de segunda a quinta-feira.",
        "Elaine e Marcos não folgam juntos. Guilherme e Adriano não folgam juntos.",
        "Marcos: evitar folga na segunda e na terça. O salão não faz dobra.",
    ]),
    Setor("Cozinha", [
        Pessoa("Rafael", MANHA, DOBRA_1130, sem_dobra=(1, 2), obs="não dobra terça e quarta; cobre Miro"),
        Pessoa("Felix", MANHA, DOBRA_1130, obs="cobre Samuel"),
        Pessoa("Rony", MANHA),
        Pessoa("Jair", MANHA),
        Pessoa("Edna", MANHA, mulher=True, fds_livre=True, obs="não vem sábado e domingo"),
        Pessoa("Chef", MANHA, DOBRA_1130, folgas_fixas=(d(4, 12),), obs="folga em 04/12; prioridade nas dobras"),
        Pessoa("Candidato", MANHA, DOBRA_1130, obs="vaga em contratação"),
        Pessoa("Vinicius", NOITE, DOBRA_1130),
        Pessoa("Andressa", NOITE, DOBRA_1130, mulher=True),
        Pessoa("Samuel", NOITE, DOBRA_1130, obs="cobre Felix"),
        Pessoa("Miro", NOITE, DOBRA_1130, obs="duas segundas de folga por mês; cobre Rafael"),
        Pessoa("Daniela", NOITE, DOBRA_1130, mulher=True),
        Pessoa("Arten", NOITE, DOBRA_1130),
    ], [
        "Manhã com 7 pessoas e noite com 6, de segunda a sábado; o que falta é coberto com dobra de gente dos dois turnos.",
        "Rony, Jair e Edna não dobram. Rafael não dobra terça nem quarta.",
        "Felix e Samuel se cobrem nas folgas. Rafael e Miro se cobrem nas folgas.",
        "Miro, Rafael e Chef não folgam juntos. Rafael e Felix não folgam juntos.",
        "No máximo 2 pessoas da manhã de folga no mesmo dia.",
        "Miro folga em duas segundas-feiras por mês. Edna não vem nos fins de semana. Chef folga em 04/12.",
        "Dobras divididas de forma parecida, com mais para Rafael, Miro e Chef.",
        "Depois da dobra são 11 horas de descanso: no dia seguinte quem é da manhã não entra às 08:00. Folga, dobra de novo ou, no domingo, entra às 10:30.",
    ]),
    Setor("Pia", [
        Pessoa("Ilma", MANHA, mulher=True),
        Pessoa("Claudia", NOITE, mulher=True),
        Pessoa("Daniel", NOITE, DOBRA_1145, obs="cobre as folgas de Ilma e Claudia"),
    ], [
        "Daniel cobre as folgas. Na folga da Ilma ele faz a dobra; na folga da Claudia ele fica no turno da noite, no horário normal.",
        "De segunda a sábado, só uma pessoa da pia folga por dia (menos 02 e 27/01).",
    ]),
    Setor("Refeitório", [
        Pessoa("Joelma", MANHA, mulher=True, obs="não folga junto com Rafael da cozinha; evitar sábado"),
    ], [
        "Joelma não folga no mesmo dia que Rafael da cozinha (menos 02, 03 e 27/01, folga de toda a equipe).",
        "Evitar folga aos sábados. O refeitório não faz dobra.",
    ]),
]
