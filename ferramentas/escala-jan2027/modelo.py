"""Equipe, datas e regras da escala 5x2 de janeiro/2027, por setor.

Tudo o que é regra da casa fica neste arquivo. O otimizador (otimizador.py) lê daqui.
"""

import datetime as dt
from dataclasses import dataclass, field

ANO, MES = 2027, 1
DIAS = list(range(1, 32))  # 1 a 31 de janeiro
NOMES_DIA = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


def dia_semana(d):
    """0 = segunda ... 6 = domingo."""
    return dt.date(ANO, MES, d).weekday()


FERIADO = 1  # 01/01: restaurante fechado, não conta como folga
FOLGA_GERAL = 2  # 02/01: conta como a folga da semana de 28/12 a 03/01 (toda a equipe)
DOMINGO_GERAL = 3  # 03/01: conta como o domingo de folga do mês (toda a equipe)
FOLGA_GERAL_27 = 27  # 27/01 (quarta): folga geral de toda a equipe, conta como uma das 2 folgas da semana
FOLGAS_FIXAS = (FOLGA_GERAL, DOMINGO_GERAL, FOLGA_GERAL_27)
ABERTOS = [d for d in DIAS if d not in (FERIADO,) + FOLGAS_FIXAS]  # 04/01 a 31/01, menos 27/01
DOMINGOS = [d for d in DIAS if dia_semana(d) == 6]  # 03, 10, 17, 24, 31
# Domingos de folga: homens só 03/01; mulheres 03/01 e 17/01 (quinzenal)
DOMINGO_MULHERES = 17
SEMANAS = [list(range(i, i + 7)) for i in (4, 11, 18, 25)]  # segunda a domingo, 2 folgas cada
SEGUNDAS = [d for d in DIAS if dia_semana(d) == 0]

# Horários
MANHA = ("08:00", "17:24", "1h")
NOITE = ("13:30", "22:48", "1h")
SALAO = ("11:30", "21:54", "2h")
DOMINGO = ("10:30", "19:54", "1h")
DOBRA_BAR = ("11:00", "23:00", "2h")
DOBRA_1130 = ("11:30", "23:00", "2h")  # Sushi, Pia e Cozinha


@dataclass
class Pessoa:
    nome: str
    turno: str  # "manha", "noite" ou "salao"
    horario: tuple
    mulher: bool = False
    domingos_fixos: list = field(default_factory=list)  # domingos de folga já definidos
    dobra: tuple | None = None  # horário da dobra (None = não faz dobra)
    sem_dobra_dias: set = field(default_factory=set)  # dias da semana sem dobra (0 = segunda)
    folga_fim_de_semana: bool = False  # folga fixa todo sábado e domingo
    segundas_folga: int = 0  # quantidade de segundas de folga no mês
    observacao: str = ""

    @property
    def chave(self):
        return self.nome


@dataclass
class Setor:
    nome: str
    pessoas: list
    regras: list  # textos para a descrição


BAR = Setor("Bar", [
    Pessoa("Rafael", "manha", MANHA, dobra=DOBRA_BAR,
           observacao=""),
    Pessoa("Vinicius", "noite", NOITE, dobra=DOBRA_BAR,
           observacao=""),
], [
    "Quando um folga, o outro faz dobra das 11:00 às 23:00 (2h de intervalo).",
    "Os dois nunca folgam no mesmo dia.",
])

SUSHI = Setor("Sushi", [
    Pessoa("Diogo", "manha", MANHA, dobra=DOBRA_1130,
           observacao=""),
    Pessoa("Allan", "noite", NOITE, dobra=DOBRA_1130,
           observacao=""),
], [
    "Quando um folga, o outro faz dobra das 11:30 às 23:00 (2h de intervalo).",
    "Os dois nunca folgam no mesmo dia.",
])

SALAO_S = Setor("Salão", [
    Pessoa("Juliana", "manha", MANHA, mulher=True, observacao="Só um turno (manhã, 08:00 às 17:24); conta como 1 pessoa no dia"),
    Pessoa("Elaine", "salao", SALAO, mulher=True, observacao="Não folga junto com Marcos"),
    Pessoa("Sivanilda", "salao", SALAO, mulher=True),
    Pessoa("Marcos", "salao", SALAO, observacao="Não folga junto com Elaine nem com Miro (cozinha)"),
    Pessoa("Adriano", "salao", SALAO, observacao="Não folga junto com Guilherme"),
    Pessoa("Guilherme", "salao", SALAO, observacao="Não folga junto com Adriano"),
    Pessoa("Jonatan", "salao", SALAO),
    Pessoa("Candidato", "salao", SALAO, observacao="Vaga em contratação"),
], [
    "Sem dobra no salão.",
    "Mínimo de 6 pessoas trabalhando por dia (Juliana conta como 1, só no turno da manhã).",
    "Quando não dá para ter 6, o dia com 5 pessoas fica de segunda a quarta-feira.",
    "Elaine e Marcos não folgam juntos; Guilherme e Adriano não folgam juntos; Marcos não folga junto com Miro (cozinha).",
])

COZINHA = Setor("Cozinha", [
    Pessoa("Rafael", "manha", MANHA, dobra=DOBRA_1130, sem_dobra_dias={1, 2},
           observacao="Sem dobra terça e quarta; cobre Miro"),
    Pessoa("Felix", "manha", MANHA, dobra=DOBRA_1130, observacao="Cobre Samuel"),
    Pessoa("Rony", "manha", MANHA, observacao="Não faz dobra"),
    Pessoa("Jair", "manha", MANHA, observacao="Não faz dobra"),
    Pessoa("Edna", "manha", MANHA, mulher=True, folga_fim_de_semana=True,
           observacao="Não vem sábado e domingo (folgas fixas); não faz dobra"),
    Pessoa("Chef", "manha", MANHA, dobra=DOBRA_1130, observacao="Cobre Andressa"),
    Pessoa("Moura", "manha", MANHA, dobra=DOBRA_1130, observacao="Cobre Arten"),
    Pessoa("Vinicius", "noite", NOITE, dobra=DOBRA_1130, observacao="Dobra nos dias que faltam"),
    Pessoa("Andressa", "noite", NOITE, mulher=True, dobra=DOBRA_1130, observacao="Cobre Chef"),
    Pessoa("Samuel", "noite", NOITE, dobra=DOBRA_1130, observacao="Cobre Felix"),
    Pessoa("Miro", "noite", NOITE, dobra=DOBRA_1130, segundas_folga=2,
           observacao="Folga fixa em duas segundas-feiras; cobre Rafael; não folga junto com Marcos (salão)"),
    Pessoa("Daniela", "noite", NOITE, mulher=True, dobra=DOBRA_1130, observacao="Dobra nos dias que faltam"),
    Pessoa("Arten", "noite", NOITE, dobra=DOBRA_1130, observacao="Cobre Moura"),
], [
    "Manhã sempre com 7 pessoas e noite com 6 (de segunda a sábado); o que faltar é coberto com dobra (11:30 às 23:00, 2h de intervalo).",
    "Rony, Jair e Edna não fazem dobra. Rafael não dobra terça e quarta.",
    "Pares que se cobrem (folga de um = dobra do outro): Felix e Samuel, Rafael e Miro, Moura e Arten, Chef e Andressa.",
    "Daniela e Vinicius dobram nos dias que faltam (folgas de Rony, Jair e Edna).",
    "Miro, Rafael e Chef não folgam juntos; Rafael e Felix não folgam juntos; no máximo 2 da manhã de folga no mesmo dia.",
    "Dobras distribuídas de forma parecida, com mais para Rafael, Miro e Chef.",
])

PIA = Setor("Pia", [
    Pessoa("Ilma", "manha", MANHA, mulher=True),
    Pessoa("Claudia", "noite", NOITE, mulher=True),
    Pessoa("Daniel", "noite", NOITE, dobra=DOBRA_1130, observacao="Cobre as folgas de Ilma e Claudia"),
], [
    "Daniel cobre as folgas de Ilma e Claudia: na folga da Ilma faz dobra (11:30 às 23:00, 2h de intervalo); na folga da Claudia fica no turno da noite.",
    "Nunca duas pessoas da pia de folga no mesmo dia.",
])

REFEITORIO = Setor("Refeitório", [
    Pessoa("Joelma", "manha", MANHA, mulher=True,
           observacao="Não folga no mesmo dia que Rafael da cozinha; evitar folga no sábado"),
], [
    "Joelma não folga no mesmo dia que Rafael da cozinha.",
    "Evitar folga aos sábados.",
])

SETORES = [BAR, SUSHI, SALAO_S, COZINHA, PIA, REFEITORIO]

REGRAS_GERAIS = [
    "Escala 5x2: duas folgas por semana (segunda a domingo) para cada funcionário.",
    "01/01 (sexta): feriado, restaurante fechado. Não conta como folga.",
    "02/01 (sábado): folga de toda a equipe, contada como a folga da semana de 28/12 a 03/01.",
    "03/01 (domingo): folga de toda a equipe, contada como o domingo de folga do mês.",
    "Domingos: horário único das 10:30 às 19:54 (1h de intervalo), sem dobra.",
    "Domingo de folga: homens 1 por mês (03/01); mulheres 2 por mês, quinzenalmente (03/01 e 17/01). "
    "Os outros domingos (10, 24 e 31; e 17 para os homens) são de trabalho.",
    "27/01 (quarta): folga geral de toda a equipe, contada como uma das 2 folgas da semana de 25 a 31/01 "
    "(cada pessoa tem só mais 1 folga nessa semana).",
    "Semanas do mês (segunda a domingo): 04 a 10, 11 a 17, 18 a 24 e 25 a 31, cada uma com 2 folgas por pessoa. "
    "Na conta do mês entram 02/01, 03/01 e 27/01; o feriado de 01/01 não entra.",
    "Nunca mais de 5 dias seguidos de trabalho.",
    "Evitar duas folgas em dias seguidos (02 e 03/01 são seguidas para todos por causa das regras acima; Edna folga sábado e domingo). "
    "Também se evita folga em 26/01 e 28/01, colada na folga geral de 27/01.",
    "Intervalo de 11 horas entre jornadas: quem faz dobra (termina às 23:00) não pode entrar às 08:00 no dia seguinte. "
    "Por isso a dobra de quem é da manhã cai no sábado (domingo começa às 10:30) ou na véspera da própria folga.",
]
