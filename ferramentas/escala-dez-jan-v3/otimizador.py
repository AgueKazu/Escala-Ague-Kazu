"""Escolhe folgas e dobras com o OR-Tools (CP-SAT), um setor por vez.

O que é obrigatório vira restrição; o que é "evitar" ou pode não caber vira penalidade.
Códigos: F folga, B dobra, T trabalho, X feriado.
"""

from itertools import combinations

from ortools.sat.python import cp_model

from modelo import ABERTOS, ANTES, DEZ, FERIADOS, GERAIS, JAN, PEDIDOS, RECALCULAR, SEMANA_VIRADA, SEMANAS, SETORES, TODOS, UM, MANHA, d, dom


NUCLEOS = 4


def resolver(setor, escala, tempo, anterior, dobradinha=False):
    m = cp_model.CpModel()
    f, b, pen = {}, {}, []
    nomes = [p.nome for p in setor.pessoas]

    def P(peso, v):
        pen.append(peso * v)

    def nova(expr_min, teto=1):
        """Variável que vale pelo menos a expressão (0 se a expressão for <= 0)."""
        v = m.NewIntVar(0, teto, "")
        m.Add(v >= expr_min)
        return v

    for p in setor.pessoas:
        n = p.nome
        for x in TODOS:
            f[n, x] = m.NewBoolVar("")
            b[n, x] = m.NewBoolVar("")
            m.Add(f[n, x] + b[n, x] <= 1)
            if not p.dobra or dom(x) or x.weekday() in p.sem_dobra or x not in ABERTOS:
                m.Add(b[n, x] == 0)
        for x in GERAIS + list(p.folgas_fixas):
            m.Add(f[n, x] == 1)
        for x in FERIADOS:
            m.Add(f[n, x] == 0)
        if anterior and RECALCULAR:
            for x in TODOS:
                if x in RECALCULAR:  # mexer o mínimo no que já foi publicado
                    ant = anterior[setor.nome][n][x]
                    custo = 8 if d(4, 1) <= x <= d(10, 1) else 40  # a semana das trocas pode mexer mais
                    P(custo, 1 - f[n, x] if ant == "F" else f[n, x])
                    P(custo, 1 - b[n, x] if ant == "B" else b[n, x])
                else:
                    m.Add(f[n, x] == (anterior[setor.nome][n][x] == "F"))
                    m.Add(b[n, x] == (anterior[setor.nome][n][x] == "B"))

        for s_, n_, x, folga in PEDIDOS:
            if (s_, n_) == (setor.nome, n):
                m.Add(f[n, x] == folga)

        for sem in SEMANAS:
            tot = sum(f[n, x] for x in sem)
            if sem is SEMANA_VIRADA:  # 02 e 03/01 já são as duas; 3ª só para não passar de 5 dias seguidos
                m.Add(tot <= 3)
                P(150, tot - 2)
            else:
                m.Add(tot == (3 if p.fds_livre and (ANTES in sem or d(27, 1) in sem) else 2))
        for i in range(len(TODOS) - 5):  # nunca 6 dias seguidos de trabalho
            jan = TODOS[i:i + 6]
            if not any(x in FERIADOS for x in jan):
                m.Add(sum(f[n, x] for x in jan) >= 1)

        # domingos de folga
        if p.fds_livre:
            for x in ABERTOS:
                if x.weekday() >= 5:
                    m.Add(f[n, x] == 1)
        elif p.mulher:  # quinzenal: 06 e 20/12 ou 13 e 27/12; 03 e 17/01
            m.Add(f[n, d(6, 12)] == f[n, d(20, 12)])
            m.Add(f[n, d(13, 12)] == f[n, d(27, 12)])
            m.Add(f[n, d(6, 12)] + f[n, d(13, 12)] == 1)
            for x in (10, 17, 24, 31):
                m.Add(f[n, d(x, 1)] == (x == 17))
        else:
            m.Add(sum(f[n, x] for x in DEZ if dom(x)) == 1)
            for x in (10, 17, 24, 31):
                m.Add(f[n, d(x, 1)] == 0)

        if dobradinha and not p.fds_livre:  # teste: uma dobradinha para cada um, além de 02 e 03/01
            pares = []
            for x in JAN[3:-1]:
                v = m.NewBoolVar("")
                m.Add(v <= f[n, x])
                m.Add(v <= f[n, x + UM])
                m.Add(v >= f[n, x] + f[n, x + UM] - 1)
                pares.append(v)
            m.Add(sum(pares) == 1)

        # evitar folgas em dias seguidos (e coladas em 01/01, que já é parado)
        if not p.fds_livre:
            for x in TODOS[:-1]:
                if x not in (d(2, 1),):
                    P(200 if setor.nome == "Cozinha" else 90, nova(f[n, x] + f[n, x + UM] - 1))
            P(60, f[n, d(31, 12)])
            P(20, f[n, d(24, 12)] + f[n, d(26, 12)])
            for x in TODOS[:-2]:  # preferir folgas espalhadas na semana
                P(2, nova(f[n, x] + f[n, x + 2 * UM] - 1))

        # 11h entre jornadas: dobra até 23:00 e entrada às 08:00 não pode
        if p.horario == MANHA:
            for x in TODOS[:-1]:
                if not dom(x + UM) and x + UM not in FERIADOS:
                    m.Add(b[n, x] <= f[n, x + UM] + b[n, x + UM])
            for x in TODOS[:-2]:  # no máximo duas dobras coladas
                P(40, nova(b[n, x] + b[n, x + UM] + b[n, x + 2 * UM] - 2))
        else:
            for x in TODOS[:-1]:
                P(1, nova(b[n, x] + b[n, x + UM] - 1))

    uteis = [x for x in ABERTOS if not dom(x)]

    if setor.nome in ("Bar", "Sushi"):
        a, c = nomes
        for x in ABERTOS:
            m.Add(f[a, x] + f[c, x] <= 1)
        for x in uteis:
            m.Add(b[a, x] == f[c, x])
            m.Add(b[c, x] == f[a, x])

    elif setor.nome == "Pia":
        for x in ABERTOS:
            m.Add(sum(f[n, x] for n in nomes) <= (2 if dom(x) else 1))
            if dom(x):
                P(20, nova(sum(f[n, x] for n in nomes) - 1))
        for x in uteis:
            m.Add(b["Daniel", x] == f["Ilma", x])

    elif setor.nome == "Salão":
        for x in ABERTOS:
            m.Add(f["Elaine", x] + f["Marcos", x] <= 1)
            m.Add(f["Guilherme", x] + f["Adriano", x] <= 1)
            conta = nomes if dom(x) else nomes[1:]
            faltam = 5 - sum(1 - f[n, x] for n in conta)
            peso = 100 if x.weekday() <= 3 else 2000
            P(peso, nova(faltam, 5))
            P(3000, nova(faltam - 1, 5))
            if not dom(x):  # Juliana de folga quando o salão já está curto pesa mais
                P(30, nova(faltam + f["Juliana", x] - 1, 5))
            if x.weekday() <= 1:
                P(40, f["Marcos", x])

    elif setor.nome == "Cozinha":
        manha = [p.nome for p in setor.pessoas if p.horario == MANHA]
        noite = [n for n in nomes if n not in manha]
        for mes in (DEZ, JAN):
            m.Add(sum(f["Miro", x] for x in mes if x.weekday() == 0) == 2)
        for x in ABERTOS:
            for a, c in list(combinations(("Miro", "Rafael", "Chef"), 2)) + [("Rafael", "Felix")]:
                m.Add(f[a, x] + f[c, x] <= 1)
            fora_m = sum(f[n, x] for n in manha)
            # Edna nunca vem no fim de semana; por isso ali o limite pode chegar a 3 com ela
            m.Add(fora_m <= (3 if x.weekday() >= 5 else 2))
            P(300, nova(fora_m - 2))
            if dom(x):
                todos = sum(f[n, x] for n in nomes)
                P(80, nova(todos - 4, 13))
                P(200, nova(todos - 5, 13))
                continue
            falta_m = nova(fora_m - sum(b[n, x] for n in noite), 7)
            falta_n = nova(sum(f[n, x] - 0 for n in noite) - sum(b[n, x] for n in manha), 6)
            for v in (falta_m, falta_n):
                P(1000, v)
                P(1500, nova(v - 1, 7))
            for a, c in (("Felix", "Samuel"), ("Rafael", "Miro")):
                m.Add(f[a, x] + f[c, x] <= 1)
                P(600, nova(f[a, x] - b[c, x]))
                P(600, nova(f[c, x] - b[a, x]))
        # Joelma (refeitório) folga em 17/01 e não pode folgar com Rafael: deixa dois dias livres para ela
        pares = {q: m.NewBoolVar("") for q in ((19, 21), (19, 22), (20, 22))}
        m.AddExactlyOne(pares.values())
        for q, v in pares.items():
            for x in q:
                m.Add(f["Rafael", d(x, 1)] == 0).OnlyEnforceIf(v)
        for mes in (DEZ, JAN):
            tot = {n: sum(b[n, x] for x in mes) for n in nomes}
            for n in nomes:
                P(20, tot[n])  # nada de dobra sem necessidade
            for grupo in (nomes,):
                normais = [p.nome for p in setor.pessoas if p.nome in grupo and p.dobra
                           and p.nome not in ("Rafael", "Miro", "Chef")]
                mx, mn = m.NewIntVar(0, 31, ""), m.NewIntVar(0, 31, "")
                for n in normais:
                    m.Add(tot[n] <= mx)
                    m.Add(tot[n] >= mn)
                P(30, mx - mn)
                for n in ("Rafael", "Miro", "Chef"):
                    if n in grupo:
                        P(30, nova(mx + 1 - tot[n], 31))
            if mes is JAN:  # os três com prioridade também parecidos entre si
                alto, baixo = m.NewIntVar(0, 31, ""), m.NewIntVar(0, 31, "")
                for n in ("Rafael", "Miro", "Chef"):
                    m.Add(tot[n] <= alto)
                    m.Add(tot[n] >= baixo)
                P(60, alto - baixo)
        for sem in SEMANAS:
            for n in nomes:
                P(150, nova(sum(b[n, x] for x in sem) - 3, 7))

    elif setor.nome == "Refeitório":
        raf = escala["Cozinha"]["Rafael"]
        for x in ABERTOS:
            if raf[x] == "F":
                P(1000, f["Joelma", x])
            if x.weekday() == 5:
                P(200, f["Joelma", x])

    m.Minimize(sum(pen))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = tempo
    s.parameters.num_workers = NUCLEOS
    s.parameters.random_seed = 7
    st = s.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise SystemExit(f"{setor.nome}: as regras obrigatórias não cabem juntas.")
    print(f"{setor.nome}: {s.StatusName(st)} · penalidade {s.ObjectiveValue():.0f} · limite {s.BestObjectiveBound():.0f}")
    return {n: {x: "X" if x in FERIADOS else "F" if s.Value(f[n, x]) else "B" if s.Value(b[n, x]) else "T"
                for x in TODOS} for n in nomes}


def montar_escala(anterior=None, tempo_cozinha=420):
    escala = {}
    for s in SETORES:
        escala[s.nome] = resolver(s, escala, tempo_cozinha if s.nome == "Cozinha" else 60, anterior)
    return escala
