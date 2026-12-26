"""Textos da descrição que aparece acima da escala, iguais no Excel e no Word."""

from modelo import MANHA, NOITE, SETORES

LEGENDA = [
    ("data", "Datas"), ("F", "Folga"), ("X", "Feriado (fechado)"),
    ("B", "Dobra"), ("DOM", "Domingo (10:30 às 19:54)"), ("T", "Trabalho normal"),
]

GERAIS_TXT = [
    "Escala 5x2: duas folgas por semana (segunda a domingo) para cada pessoa.",
    "Ninguém trabalha mais de 5 dias seguidos.",
    "Domingo tem horário único para todos, das 10:30 às 19:54 com 1 hora de intervalo, sem dobra.",
    "Domingos de folga: homens 1 por mês; mulheres 2 por mês, de 15 em 15 dias.",
    "Entre o fim de uma dobra (23:00) e a próxima entrada há pelo menos 11 horas de descanso.",
    "Folgas em dias seguidos são evitadas, menos em 02 e 03/01.",
    "Os quadros usam só cores. O horário de cada pessoa está ao lado do nome, e as datas de folga e dobra estão escritas na lista.",
]
DATAS_TXT = [
    "30/11 (segunda): contada como uma das folgas da primeira semana, igual à escala publicada em novembro. "
    "Por isso, de 01 a 06/12 cada pessoa tem mais uma folga (Edna, o fim de semana).",
    "25/12 (sexta) e 01/01 (sexta): restaurante fechado, não conta como folga.",
    "31/12 (quinta): dia normal de trabalho.",
    "02/01 (sábado): folga de toda a equipe, conta como folga da semana.",
    "03/01 (domingo): folga de toda a equipe, conta como o domingo de folga do mês. O segundo domingo das mulheres é 17/01.",
    "27/01 (quarta): folga de toda a equipe, conta como uma das duas folgas da semana. Cada pessoa tem mais uma folga de 25 a 31/01 (Edna, o fim de semana).",
]
DOBRADINHA_TXT = [
    "Janeiro já tem uma dobradinha igual para todos: 02 e 03/01.",
    "Testamos dar mais uma para cada pessoa em janeiro, no salão e na cozinha. A quantidade de dias com equipe reduzida e o total de dobras ficaram iguais, "
    "então não há ganho. Por isso as outras folgas ficaram separadas, como pedido.",
]


def turno(p):
    return "manhã" if p.horario == MANHA else "noite" if p.horario == NOITE else "salão"


def liquido(h):
    """Horas trabalhadas, já sem o intervalo."""
    a, b = (int(t[:2]) * 60 + int(t[3:]) for t in h[:2])
    m = b - a - 60 * int(h[2][0])
    return f"{m // 60}h{m % 60:02d} de trabalho"


def horarios(setor):
    grupos = {}
    for p in setor.pessoas:
        grupos.setdefault((turno(p), p.horario), []).append(p.nome)
    saida = [f"{t.capitalize()}: {h[0]} às {h[1]}, {h[2]} de intervalo, {liquido(h)}. {', '.join(n)}." for (t, h), n in grupos.items()]
    dobra = {}
    for p in setor.pessoas:
        if p.dobra:
            dobra.setdefault(p.dobra, []).append(p.nome)
    for h, n in dobra.items():
        saida.append(f"Dobra: {h[0]} às {h[1]}, {h[2]} de intervalo, {liquido(h)}. {', '.join(n)}.")
    saida.append("Domingo: 10:30 às 19:54, 1h de intervalo, 8h24 de trabalho. Todos que trabalham no dia.")
    return saida


def dias(linha, mes, cod):
    return ", ".join(f"{x.day:02d}" for x in mes if linha[x] == cod) or "–"


def titulo(meses):
    return "Dezembro/2026 e Janeiro/2027" if len(meses) == 2 else meses[0][0]


def datas_txt(meses):
    if len(meses) == 2:
        return DATAS_TXT
    return [t.replace("25/12 (sexta) e ", "").replace(" (Edna, o fim de semana)", "") for t in DATAS_TXT if "/01" in t]


def cab_pessoas(meses):
    cols = [f"{c} em {n.split('/')[0].lower()}" for n, _ in meses for c in ("Folgas", "Dobras")]
    return ["Funcionário", "Horário"] + cols + ["Observação"]


def _obs(p, meses):
    t = p.obs if len(meses) == 2 else "; ".join(o for o in p.obs.split("; ") if "/12" not in o)
    return t[:1].upper() + t[1:] or "–"


def fora_do_quadro(setor, e):
    """Pessoas que contam na equipe do dia mas não aparecem no arquivo."""
    return [n for n in e if n not in {p.nome for p in setor.pessoas}]


def nota_contagem(setor, e):
    t = CONTAGEM_TXT.get(setor.nome, "")
    if fora_do_quadro(setor, e):
        t += " A linha Manhã inclui mais uma pessoa fixa, de segunda a sexta, que não aparece no quadro."
    return t


def tabela_pessoas(setor, e, meses):
    return [[p.nome, f"{p.horario[0]}–{p.horario[1]}",
             *[v for _, mes in meses for v in (dias(e[p.nome], mes, "F"),
                                               dias(e[p.nome], mes, "B") if p.dobra else "não dobra")],
             _obs(p, meses)] for p in setor.pessoas]


def blocos(setor, atencao, meses):
    """[(título, [linhas])] na ordem em que aparecem."""
    return [
        ("Horários", horarios(setor)),
        ("Regras do setor", [t.replace(" Chef folga em 04/12.", "") if len(meses) == 1 else t for t in setor.regras if len(meses) == 2 or "20/12" not in t]),
        ("Regras gerais", GERAIS_TXT),
        ("Datas especiais", datas_txt(meses)),
        ("Dobradinha", DOBRADINHA_TXT),
        ("Pontos de atenção", atencao or ["Nenhum. Todas as regras do setor foram cumpridas."]),
    ]


def rotulos_contagem(setor):
    if setor.nome == "Cozinha":
        return ["Manhã (7)", "Noite (6)"]
    if setor.nome == "Salão":
        return ["Turno 11:30 (5)"]
    return []


CONTAGEM_TXT = {
    "Cozinha": "As linhas Manhã e Noite somam quem está no turno e quem dobra. No domingo as duas mostram o total de pessoas do dia.",
    "Salão": "A linha Turno 11:30 não conta Juliana, menos no domingo, que tem horário único.",
}
assert len(SETORES) == 6
