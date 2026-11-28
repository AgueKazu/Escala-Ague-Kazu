"""Equipe, horários, datas e regras da escala 5x2 de 30/11/2026 a 31/01/2027.

Tudo o que for regra da casa fica neste arquivo. Para mudar uma regra, mexa aqui
e rode de novo `python3 ferramentas/escala-5x2/gerar.py`.
"""

import datetime as dt
from dataclasses import dataclass, field

RESTAURANTE = "Ague Kazu"
DATA_ATUALIZACAO = dt.date.today()


def d(dia, mes):
    return dt.date(2026 if mes >= 11 else 2027, mes, dia)


INICIO, FIM = d(30, 11), d(31, 1)
DIAS = [INICIO + dt.timedelta(i) for i in range((FIM - INICIO).days + 1)]
N = len(DIAS)
IDX = {x: i for i, x in enumerate(DIAS)}
SEMANAS = [list(range(i, i + 7)) for i in range(0, N, 7)]  # segunda a domingo
SIGLA_DIA = ["SEG", "TER", "QUA", "QUI", "SEX", "SÁB", "DOM"]


def domingo(i):
    return DIAS[i].weekday() == 6


# ---------------------------------------------------------------------------
# Horários (siglas usadas nas planilhas)
# horas = horas trabalhadas já descontado o intervalo
# ---------------------------------------------------------------------------
@dataclass
class Horario:
    sigla: str
    nome: str
    inicio: str
    fim: str
    intervalo: str
    horas: float  # horas decimais trabalhadas


HORARIOS = [
    Horario("M", "Manhã", "08:00", "17:24", "1h", 8.4),
    Horario("N", "Noite", "13:30", "22:48", "1h", 8.3),
    Horario("S", "Salão", "11:30", "21:54", "2h", 8.4),
    Horario("D", "Dobra", "11:45", "23:00", "2h", 9.25),
    Horario("DOM", "Domingo", "10:30", "19:54", "1h (adotado)", 8.4),
    Horario("CM", "Cobertura da manhã", "08:00", "17:24", "1h", 8.4),
    Horario("CN", "Cobertura da noite", "13:30", "22:48", "1h", 8.3),
]
HORAS = {h.sigla: h.horas for h in HORARIOS}
TRABALHO = [h.sigla for h in HORARIOS]
SIGLAS = TRABALHO + ["F", "FE"]


def minutos(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


# Pares de horários proibidos em dias seguidos: menos de 11h de descanso (CLT, art. 66)
_h = {h.sigla: h for h in HORARIOS}
PROIBIDO_EM_SEGUIDA = {
    (a, b) for a in TRABALHO for b in TRABALHO
    if 24 * 60 - minutos(_h[a].fim) + minutos(_h[b].inicio) < 11 * 60
}
LIMITE_SEMANAL_HORAS = 44

# ---------------------------------------------------------------------------
# Datas especiais
# ---------------------------------------------------------------------------
FECHADO = {IDX[d(25, 12)], IDX[d(1, 1)]}  # restaurante fechado, não conta como folga
COLETIVA = {IDX[d(30, 11)], IDX[d(31, 12)], IDX[d(2, 1)], IDX[d(3, 1)]}  # folga de todos
DOMINGO_COLETIVO = IDX[d(3, 1)]
TODOS_TRABALHAM = {IDX[d(4, 1)]}  # ninguém folga (exceto quem não trabalha nesse dia da semana)
SEMANA_REVEILLON = next(w for w, s in enumerate(SEMANAS) if IDX[d(31, 12)] in s)

DATAS_ESPECIAIS = [
    (d(30, 11), "Folga coletiva, contada na semana (cor vermelha)"),
    (d(25, 12), "Restaurante fechado, não conta como folga (FE, verde)"),
    (d(31, 12), "Folga semanal de todos (cor vermelha)"),
    (d(1, 1), "Restaurante fechado, não conta como folga (FE, verde)"),
    (d(2, 1), "Folga semanal de todos (cor vermelha)"),
    (d(4, 1), "Todos trabalham (exceto Moura, que não trabalha às segundas)"),
    (d(3, 1), "Folga coletiva: conta como o domingo de folga de janeiro de todos. "
              "Exceção ao limite de 2 folgas na semana de 28/12 a 03/01"),
]


def dia_aberto(i):
    return i not in FECHADO and i not in COLETIVA


def mes_do_dia(i):
    """Mês da escala: 30/11 entra em dezembro."""
    return 1 if DIAS[i].month == 1 else 12


DOMINGOS = {m: [i for i in range(N) if domingo(i) and mes_do_dia(i) == m] for m in (12, 1)}


# ---------------------------------------------------------------------------
# Equipe
# ---------------------------------------------------------------------------
@dataclass
class Pessoa:
    nome: str
    setor: str
    papel: str  # manha, noite, salao, salao_manha, pia_cobertura
    sigla: str  # horário normal
    mulher: bool = False
    domingos_fixos: list = field(default_factory=list)
    folgas_obrigatorias: list = field(default_factory=list)
    evitar_folga: list = field(default_factory=list)
    evitar_folga_semana: set = field(default_factory=set)  # 0 = segunda ... 6 = domingo
    nao_trabalha: set = field(default_factory=set)  # dias da semana sem trabalho
    pode_dobrar: bool = False
    sem_dobra_semana: set = field(default_factory=set)
    prioridade_dobra: bool = False
    segundas_folga_mes: int = 0
    observacao: str = ""

    def __post_init__(self):
        self.domingos_fixos = [IDX[x] for x in self.domingos_fixos]
        self.folgas_obrigatorias = [IDX[x] for x in self.folgas_obrigatorias]
        self.evitar_folga = [IDX[x] for x in self.evitar_folga]

    @property
    def chave(self):
        return f"{self.setor}:{self.nome}"

    def __hash__(self):
        return hash(self.chave)

    def __eq__(self, o):
        return isinstance(o, Pessoa) and o.chave == self.chave

    def domingos_previstos(self, mes):
        """Quantos domingos de folga a pessoa deve ter no mês."""
        if 6 in self.nao_trabalha:
            return len(DOMINGOS[mes])
        base = 2 if self.mulher else 1
        fixos = [i for i in self.domingos_fixos if mes_do_dia(i) == mes]
        coletivos = [i for i in DOMINGOS[mes] if i in COLETIVA]
        return max(base, len(set(fixos) | set(coletivos)))


BAR = [
    Pessoa("Rafael", "Bar", "manha", "M", domingos_fixos=[d(27, 12), d(24, 1)],
           observacao="4º domingo fixo"),
    Pessoa("Vinicius", "Bar", "noite", "N", domingos_fixos=[d(20, 12), d(17, 1)],
           folgas_obrigatorias=[d(7, 12), d(14, 12)],
           observacao="3º domingo fixo; folga às segundas até 20/12"),
]
SUSHI = [
    Pessoa("Diogo", "Sushi", "manha", "M", domingos_fixos=[d(20, 12), d(17, 1)],
           observacao="3º domingo fixo"),
    Pessoa("Allan", "Sushi", "noite", "N", domingos_fixos=[d(27, 12), d(24, 1)],
           observacao="4º domingo fixo"),
]
SALAO = [
    Pessoa("Juliana", "Salão", "salao_manha", "M", mulher=True,
           observacao="Conta só no almoço"),
    Pessoa("Elaine", "Salão", "salao", "S", mulher=True, observacao="Não folga com Marcos"),
    Pessoa("Sivanilda", "Salão", "salao", "S", mulher=True, folgas_obrigatorias=[d(19, 12)],
           observacao="Folga obrigatória em 19/12"),
    Pessoa("Marcos", "Salão", "salao", "S", folgas_obrigatorias=[d(26, 12)],
           evitar_folga=[d(13, 12)], evitar_folga_semana={0, 1},
           observacao="Folga em 26/12; evitar seg, ter e 13/12"),
    Pessoa("Adriano", "Salão", "salao", "S", observacao="Não folga com Guilherme"),
    Pessoa("Guilherme", "Salão", "salao", "S", observacao="Não folga com Adriano"),
    Pessoa("Jonatan", "Salão", "salao", "S", observacao="Regras gerais"),
    Pessoa("Candidato", "Salão", "salao", "S", observacao="Regras gerais (integrante ativo)"),
]
COZINHA = [
    Pessoa("Rafael", "Cozinha", "manha", "M", domingos_fixos=[d(20, 12), d(17, 1)],
           pode_dobrar=True, sem_dobra_semana={1, 2}, prioridade_dobra=True,
           observacao="3º domingo fixo; sem dobra ter/qua"),
    Pessoa("Felix", "Cozinha", "manha", "M", pode_dobrar=True, observacao="Não folga com Rafael"),
    Pessoa("Rony", "Cozinha", "manha", "M", observacao="Não faz dobra"),
    Pessoa("Jair", "Cozinha", "manha", "M", pode_dobrar=True, observacao="Disponível para dobra"),
    Pessoa("Edna", "Cozinha", "manha", "M", mulher=True, nao_trabalha={5, 6},
           observacao="Não trabalha sáb/dom; não dobra"),
    Pessoa("Chef", "Cozinha", "manha", "M", pode_dobrar=True, prioridade_dobra=True,
           observacao="Prioridade nas dobras"),
    Pessoa("Moura", "Cozinha", "manha", "M", nao_trabalha={0, 1},
           observacao="Não trabalha seg/ter; não dobra"),
    Pessoa("Vinicius", "Cozinha", "noite", "N", pode_dobrar=True, observacao="Disponível para dobra"),
    Pessoa("Andressa", "Cozinha", "noite", "N", mulher=True, pode_dobrar=True,
           observacao="2 domingos quinzenais"),
    Pessoa("Samuel", "Cozinha", "noite", "N", pode_dobrar=True, observacao="Disponível para dobra"),
    Pessoa("Miro", "Cozinha", "noite", "N", domingos_fixos=[d(27, 12), d(24, 1)],
           pode_dobrar=True, prioridade_dobra=True, segundas_folga_mes=2,
           observacao="4º domingo fixo; 2 segundas de folga/mês"),
    Pessoa("Daniela", "Cozinha", "noite", "N", mulher=True, pode_dobrar=True,
           observacao="2 domingos quinzenais"),
    Pessoa("Arten", "Cozinha", "noite", "N", pode_dobrar=True, observacao="Disponível para dobra"),
]
PIA = [
    Pessoa("Ilma", "Pia", "manha", "M", mulher=True, observacao="Turno da manhã"),
    Pessoa("Claudia", "Pia", "noite", "N", mulher=True, observacao="Turno da noite"),
    Pessoa("Daniel", "Pia", "pia_cobertura", "N", observacao="Cobre as folgas de Ilma e Claudia"),
]
REFEITORIO = [
    Pessoa("Joelma", "Refeitório", "manha", "M", mulher=True, evitar_folga_semana={5},
           observacao="Não folga com Rafael (cozinha); evitar sábado"),
]

SETORES = [
    ("Bar", BAR), ("Sushi", SUSHI), ("Salão", SALAO),
    ("Cozinha", COZINHA), ("Pia", PIA), ("Refeitório", REFEITORIO),
]

META_SALAO = 5
META_COZINHA = {"manha": 7, "noite": 6}
PARES_SEM_FOLGA_JUNTOS = {
    "Salão": [("Elaine", "Marcos"), ("Adriano", "Guilherme")],
    "Cozinha": [("Rafael", "Felix")],
    "Pia": [("Ilma", "Claudia")],
}

# Decisões adotadas para os pontos em aberto (item 9 do pedido)
DECISOES = [
    ("Domingo 03/01", "Folga coletiva de toda a equipe; conta como o domingo de folga de janeiro."),
    ("Domingos fixos em janeiro", "Mantidos (17/01 e 24/01). Rafael e Vinicius (bar), Diogo, Allan, "
     "Rafael e Miro (cozinha) ficam com 2 domingos de folga em janeiro: 03/01 + o fixo."),
    ("Semana do Réveillon", "31/12 e 02/01 são as 2 folgas; 03/01 é a 3ª folga (exceção). "
     "Todos trabalham 28, 29 e 30/12."),
    ("Segunda 04/01", "Ninguém folga: toda a equipe volta ao trabalho. Moura continua de folga "
     "por não trabalhar às segundas."),
    ("Edna", "Sábados e domingos são as suas 2 folgas semanais."),
    ("Moura", "Segundas e terças são as suas 2 folgas semanais (exceção às folgas seguidas). "
     "Como já tem 2 folgas por semana, não sobra domingo de folga em dezembro: fica sinalizado."),
    ("Intervalo de domingo", "Adotado 1 hora: 10:30–19:54 = 8h24 trabalhadas. Pode ser alterado "
     "na tabela de horários da aba 01 (as horas são recalculadas)."),
    ("Descanso entre jornadas", "Respeitadas 11h entre um dia e outro (CLT, art. 66): quem termina "
     "às 21:54 ou depois não entra às 08:00 no dia seguinte. Por isso quem é da manhã e faz dobra "
     "folga, dobra de novo ou entra no domingo (10:30) no dia seguinte."),
    ("Limite semanal", "No máximo 44h por semana (segunda a domingo). Na prática, até 2 dobras por "
     "semana por pessoa."),
    ("Dobra x início da manhã", "A dobra começa às 11:45 e não cobre das 08:00 às 11:45. "
     "Na cozinha, a dobra de alguém da noite conta para a manhã a partir do almoço."),
    ("Horário noturno", "5 jornadas da noite somam 41h30 e 5 da manhã somam 42h (informativo)."),
    ("Refeitório", "Ninguém foi indicado para cobrir Joelma: os dias de folga dela aparecem como "
     "'Cobertura a definir'."),
    ("Candidato", "Considerado integrante ativo do salão, com a regra masculina de domingo "
     "(1 por mês). Chef e Moura também foram considerados com a regra masculina."),
    ("Domingo", "Turno único no horário especial para todos; não há dobra aos domingos."),
]
