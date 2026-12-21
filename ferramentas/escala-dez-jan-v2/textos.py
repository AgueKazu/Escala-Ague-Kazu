"""Textos da descrição que aparece acima da escala, iguais no Excel e no Word."""

from modelo import MANHA, NOITE, SETORES

LEGENDA = [
    ("data", "Datas"), ("F", "FOLGA: folga"), ("X", "FER: feriado, restaurante fechado"),
    ("B", "Dobra (horário na célula)"), ("DOM", "Domingo (10:30 às 19:54)"),
]

GERAIS_TXT = [
    "Escala 5x2: duas folgas por semana (segunda a domingo) para cada pessoa.",
    "Ninguém trabalha mais de 5 dias seguidos.",
    "Domingo tem horário único para todos, das 10:30 às 19:54 com 1 hora de intervalo, sem dobra.",
    "Domingos de folga: homens 1 por mês; mulheres 2 por mês, de 15 em 15 dias.",
    "Entre o fim de uma dobra (23:00) e a próxima entrada há pelo menos 11 horas de descanso.",
    "Folgas em dias seguidos são evitadas, menos em 02 e 03/01.",
]
DATAS_TXT = [
    "30/11 (segunda): contada como uma das folgas da primeira semana, igual à escala publicada em novembro. "
    "Por isso, de 01 a 06/12 cada pessoa tem mais uma folga (Edna, o fim de semana).",
    "25/12 (sexta) e 01/01 (sexta): restaurante fechado, não conta como folga.",
    "31/12 (quinta): dia normal de trabalho.",
    "02/01 (sábado): folga de toda a equipe, conta como folga da semana.",
    "03/01 (domingo): folga de toda a equipe, conta como o domingo de folga do mês. O segundo domingo das mulheres é 17/01.",
]


def turno(p):
    return "manhã" if p.horario == MANHA else "noite" if p.horario == NOITE else "salão"


def horarios(setor):
    grupos = {}
    for p in setor.pessoas:
        grupos.setdefault((turno(p), p.horario), []).append(p.nome)
    saida = [f"{t.capitalize()}: {h[0]} às {h[1]}, {h[2]} de intervalo. {', '.join(n)}." for (t, h), n in grupos.items()]
    dobra = {}
    for p in setor.pessoas:
        if p.dobra:
            dobra.setdefault(p.dobra, []).append(p.nome)
    for h, n in dobra.items():
        saida.append(f"Dobra: {h[0]} às {h[1]}, {h[2]} de intervalo. {', '.join(n)}.")
    saida.append("Domingo: 10:30 às 19:54, 1h de intervalo. Todos que trabalham no dia.")
    return saida


def dias(linha, mes, cod):
    return ", ".join(f"{x.day:02d}" for x in mes if linha[x] == cod) or "–"


def titulo(meses):
    return "Dezembro/2026 e Janeiro/2027" if len(meses) == 2 else meses[0][0]


def datas_txt(meses):
    if len(meses) == 2:
        return DATAS_TXT
    return [t.replace("25/12 (sexta) e ", "") for t in DATAS_TXT if "/01" in t]


def cab_pessoas(meses):
    cols = [f"{c} em {n.split('/')[0].lower()}" for n, _ in meses for c in ("Folgas", "Dobras")]
    return ["Funcionário", "Horário"] + cols + ["Observação"]


def tabela_pessoas(setor, e, meses):
    return [[p.nome, f"{p.horario[0]}–{p.horario[1]}",
             *[v for _, mes in meses for v in (dias(e[p.nome], mes, "F"),
                                               dias(e[p.nome], mes, "B") if p.dobra else "não dobra")],
             ("–" if len(meses) == 1 and "20/12" in p.obs else p.obs[:1].upper() + p.obs[1:]) or "–"] for p in setor.pessoas]


def blocos(setor, atencao, meses):
    """[(título, [linhas])] na ordem em que aparecem."""
    return [
        ("Horários", horarios(setor)),
        ("Regras do setor", [t for t in setor.regras if len(meses) == 2 or "20/12" not in t]),
        ("Regras gerais", GERAIS_TXT),
        ("Datas especiais", datas_txt(meses)),
        ("Pontos de atenção", atencao or ["Nenhum. Todas as regras do setor foram cumpridas."]),
    ]


def rotulos_contagem(setor):
    if setor.nome == "Cozinha":
        return ["Manhã (7)", "Noite (6)"]
    if setor.nome == "Salão":
        return ["Turno 11:30 (5)"]
    return ["Pessoas no dia"]


CONTAGEM_TXT = {
    "Cozinha": "As linhas Manhã e Noite somam quem está no turno e quem dobra. No domingo as duas mostram o total de pessoas do dia.",
    "Salão": "A linha Turno 11:30 não conta Juliana, menos no domingo, que tem horário único.",
}
assert len(SETORES) == 6
