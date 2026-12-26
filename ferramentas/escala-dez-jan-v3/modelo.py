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
GERAIS = [ANTES, d(31, 12), d(2, 1), d(3, 1)]  # folga de toda a equipe
SEMANAS = [TODOS[i:i + 7] for i in range(0, len(TODOS), 7)]  # segunda a domingo
SEMANA_VIRADA = SEMANAS[4]  # 28/12 a 03/01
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
    trabalha_em: tuple = ()  # dias em que não pode folgar
    domingo_dez: int | None = None  # domingo fixo de folga em dezembro (1 = primeiro)
    nao_vem: tuple = ()  # dias da semana em que nunca trabalha (já são as folgas da semana)
    obs: str = ""


@dataclass
class Setor:
    nome: str
    pessoas: list
    regras: list


SETORES = [
    Setor("Bar", [
        Pessoa("Rafael", MANHA, DOBRA_1145, domingo_dez=4, obs="folga fixa no 4º domingo (27/12)"),
        Pessoa("Vinicius", NOITE, DOBRA_1145, folgas_fixas=(d(7, 12), d(14, 12)), domingo_dez=3,
               obs="folga fixa no 3º domingo (20/12); segunda-feira fixa de folga até 20/12"),
    ], [
        "Quando um folga, o outro faz a dobra; os dois nunca folgam no mesmo dia (menos 31/12, 02 e 03/01).",
        "Vinicius folga toda segunda-feira até 20/12 (07 e 14/12).",
        "Depois da dobra são 11 horas de descanso: Rafael só dobra no sábado (domingo entra 10:30) ou na véspera da própria folga, ou emenda duas dobras antes dela.",
    ]),
    Setor("Sushi", [
        Pessoa("Diogo", MANHA, DOBRA_1145, domingo_dez=3, obs="folga fixa no 3º domingo (20/12)"),
        Pessoa("Allan", NOITE, DOBRA_1145, domingo_dez=4, obs="folga fixa no 4º domingo (27/12)"),
    ], [
        "Quando um folga, o outro faz a dobra; os dois nunca folgam no mesmo dia (menos 31/12, 02 e 03/01).",
        "Depois da dobra são 11 horas de descanso: Diogo só dobra no sábado (domingo entra 10:30) ou na véspera da própria folga, ou emenda duas dobras antes dela.",
    ]),
    Setor("Salão", [
        Pessoa("Juliana", MANHA, mulher=True, obs="contada só no turno da manhã"),
        Pessoa("Elaine", SALAO, mulher=True, obs="não folga junto com Marcos"),
        Pessoa("Sivanilda", SALAO, mulher=True, folgas_fixas=(d(19, 12),), obs="folga pedida em 19/12"),
        Pessoa("Marcos", SALAO, folgas_fixas=(d(26, 12),), trabalha_em=(d(13, 12),),
               obs="folga pedida em 26/12; trabalha em 13/12; não folga junto com Elaine; evitar folga segunda e terça"),
        Pessoa("Adriano", SALAO, obs="não folga junto com Guilherme"),
        Pessoa("Guilherme", SALAO, obs="não folga junto com Adriano"),
        Pessoa("Jonatan", SALAO),
        Pessoa("Candidato", SALAO, obs="vaga em contratação"),
    ], [
        "Mínimo de 5 pessoas no turno das 11:30 às 21:54. Juliana não entra nessa conta, porque sai às 17:24; no domingo ela conta, porque o horário é único.",
        "Quando não dá para ter 5, o dia com menos gente fica de segunda a quinta-feira.",
        "Elaine e Marcos não folgam juntos. Guilherme e Adriano não folgam juntos.",
        "Marcos: evitar folga na segunda e na terça, trabalha em 13/12 e folga em 26/12. Sivanilda folga em 19/12.",
        "O salão não faz dobra.",
    ]),
    Setor("Cozinha", [
        Pessoa("Rafael", MANHA, DOBRA_1130, sem_dobra=(1, 2), domingo_dez=3,
               obs="folga fixa no 3º domingo (20/12); não dobra terça e quarta; mais dobras"),
        Pessoa("Felix", MANHA, DOBRA_1130, obs="não folga junto com Rafael"),
        Pessoa("Rony", MANHA, obs="não dobra"),
        Pessoa("Jair", MANHA, DOBRA_1130),
        Pessoa("Edna", MANHA, mulher=True, fds_livre=True, obs="não vem sábado e domingo; não dobra"),
        Pessoa("Chef", MANHA, DOBRA_1130, obs="mais dobras"),
        Pessoa("Moura", MANHA, nao_vem=(0, 1), obs="não vem segunda e terça; não dobra"),
        Pessoa("Vinicius", NOITE, DOBRA_1130),
        Pessoa("Andressa", NOITE, DOBRA_1130, mulher=True),
        Pessoa("Samuel", NOITE, DOBRA_1130),
        Pessoa("Miro", NOITE, DOBRA_1130, domingo_dez=4,
               obs="folga fixa no 4º domingo (27/12); duas segundas de folga por mês; mais dobras"),
        Pessoa("Daniela", NOITE, DOBRA_1130, mulher=True),
        Pessoa("Arten", NOITE, DOBRA_1130),
    ], [
        "Manhã com 7 pessoas e noite com 6, de segunda a sábado; o que falta é coberto com dobra de gente dos dois turnos.",
        "Rony, Edna e Moura não dobram. Rafael não dobra terça nem quarta.",
        "Miro, Rafael e Chef não folgam juntos. Rafael e Felix não folgam juntos.",
        "No máximo 2 pessoas da manhã de folga no mesmo dia, sem contar Edna no fim de semana.",
        "Miro folga em duas segundas-feiras por mês. Edna não vem nos fins de semana. Moura não vem segunda nem terça.",
        "Dobras divididas de forma parecida, com mais para Rafael, Miro e Chef.",
        "Depois da dobra são 11 horas de descanso: quem é da manhã só dobra no sábado ou na véspera da própria folga, ou emenda duas dobras antes dela.",
    ]),
    Setor("Pia", [
        Pessoa("Ilma", MANHA, mulher=True),
        Pessoa("Claudia", NOITE, mulher=True),
        Pessoa("Daniel", NOITE, DOBRA_1145, obs="cobre as folgas de Ilma e Claudia"),
    ], [
        "Daniel cobre as folgas. Na folga da Ilma ele faz a dobra; na folga da Claudia ele fica no turno da noite, no horário normal.",
        "De segunda a sábado, só uma pessoa da pia folga por dia (menos 31/12 e 02/01).",
    ]),
    Setor("Refeitório", [
        Pessoa("Joelma", MANHA, mulher=True, obs="não folga junto com Rafael da cozinha; evitar sábado"),
    ], [
        "Joelma não folga no mesmo dia que Rafael da cozinha (menos 31/12, 02 e 03/01, folga de toda a equipe).",
        "Evitar folga aos sábados. O refeitório não faz dobra.",
    ]),
]


def fixo(p):
    """Quem tem dias fixos sem vir (Edna e Moura) fica fora da conta de dobradinha."""
    return p.fds_livre or bool(p.nao_vem)


def pares_dobradinha():
    """Dias seguidos que contam como dobradinha. Folga em 01/12 emenda em 30/11 e em 04/01 emenda no recesso."""
    return [(x, x + UM) for x in TODOS[:-1] if x + UM in ABERTOS and x not in FERIADOS]
