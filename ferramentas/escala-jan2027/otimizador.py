"""Escolhe as folgas e as dobras de janeiro/2027 com o OR-Tools (CP-SAT).

Regras de lei e de contrato (5x2, 5 dias seguidos, domingos, 11h entre jornadas) são
obrigatórias. As preferências da casa entram como penalidade: o otimizador cumpre todas
que conseguir e a conferência lista o que sobrar.
"""

from ortools.sat.python import cp_model

from modelo import (ABERTOS, DOMINGO_MULHERES, DOMINGOS, FOLGA_GERAL_27, FOLGAS_FIXAS, SEGUNDAS, SEMANAS,
                    SETORES, dia_semana)


def montar_escala(tempo=120):
    m = cp_model.CpModel()
    f, b = {}, {}  # f[(setor, nome, dia)] = folga ; b[...] = dobra
    pen = []  # (peso, variável)

    def P(peso, var):
        pen.append((peso, var))

    pessoas = {s.nome: {p.nome: p for p in s.pessoas} for s in SETORES}

    for s in SETORES:
        for p in s.pessoas:
            k = (s.nome, p.nome)
            for d in ABERTOS:
                f[k + (d,)] = m.NewBoolVar(f"f_{s.nome}_{p.nome}_{d}")
                if p.dobra and dia_semana(d) != 6 and dia_semana(d) not in p.sem_dobra_dias:
                    b[k + (d,)] = m.NewBoolVar(f"b_{s.nome}_{p.nome}_{d}")
                    m.Add(b[k + (d,)] + f[k + (d,)] <= 1)
            # folgas fixas (02, 03 e 27/01) valem 1; os outros dias são escolhidos
            F = lambda d, k=k: 1 if d in FOLGAS_FIXAS else f[k + (d,)]  # noqa: E731

            # 5x2: duas folgas por semana (27/01 já é uma delas na última semana).
            # Edna folga todo sábado e domingo; na semana de 27/01 fica com 3 folgas.
            for sem in SEMANAS:
                extra = 1 if p.folga_fim_de_semana and FOLGA_GERAL_27 in sem else 0
                m.Add(sum(F(d) for d in sem) == 2 + extra)
            # no máximo 5 dias seguidos (02 e 03/01 são folga, a contagem começa em 04/01)
            for ini in range(4, 32 - 5):
                m.Add(sum(F(d) for d in range(ini, ini + 6)) >= 1)

            # domingos
            if p.folga_fim_de_semana:
                for d in ABERTOS:
                    if dia_semana(d) in (5, 6):
                        m.Add(F(d) == 1)
            else:
                # 03/01 já é folga de todos; mulheres folgam também em 17/01 (quinzenal)
                for dom in DOMINGOS:
                    if dom in ABERTOS:
                        m.Add(F(dom) == (1 if p.mulher and dom == DOMINGO_MULHERES else 0))

            if p.segundas_folga:
                m.Add(sum(F(d) for d in SEGUNDAS if d in ABERTOS) == p.segundas_folga)

            # evitar folgas seguidas (03/01 + 04/01 também conta)
            if not p.folga_fim_de_semana:
                P(60, F(4))  # seria a 3ª folga seguida (02, 03 e 04)
                for d in range(4, 31):
                    v = m.NewBoolVar("")
                    m.Add(v >= F(d) + F(d + 1) - 1)
                    P(6, v)

            # 11h entre jornadas: dobra termina 23:00; turno da manhã entra 08:00
            if p.turno == "manha":
                for d in ABERTOS:
                    if k + (d,) in b and d + 1 <= 31 and dia_semana(d + 1) != 6:
                        m.Add(F(d + 1) == 1).OnlyEnforceIf(b[k + (d,)])

    def Fx(setor, nome, d):
        return f[(setor, nome, d)]

    def Bx(setor, nome, d):
        return b.get((setor, nome, d), 0)

    semana_util = [d for d in ABERTOS if dia_semana(d) != 6]

    # ---------------- Bar e Sushi: um cobre o outro ----------------
    for setor, manha, noite in (("Bar", "Rafael", "Vinicius"), ("Sushi", "Diogo", "Allan")):
        for d in ABERTOS:
            m.Add(Fx(setor, manha, d) + Fx(setor, noite, d) <= 1)
        for d in semana_util:
            m.Add(Bx(setor, manha, d) == Fx(setor, noite, d))
            m.Add(Bx(setor, noite, d) == Fx(setor, manha, d))

    # ---------------- Pia ----------------
    for d in semana_util:  # no domingo 17/01 Ilma e Claudia folgam juntas (regra das mulheres)
        m.Add(sum(Fx("Pia", n, d) for n in ("Ilma", "Claudia", "Daniel")) <= 1)
    for d in semana_util:
        m.Add(Bx("Pia", "Daniel", d) == Fx("Pia", "Ilma", d))

    # ---------------- Salão ----------------
    todos_salao = list(pessoas["Salão"])
    for d in ABERTOS:
        m.Add(Fx("Salão", "Elaine", d) + Fx("Salão", "Marcos", d) <= 1)
        m.Add(Fx("Salão", "Guilherme", d) + Fx("Salão", "Adriano", d) <= 1)
        m.Add(Fx("Salão", "Marcos", d) + Fx("Cozinha", "Miro", d) <= 1)
        trabalhando = sum(1 - Fx("Salão", n, d) for n in todos_salao)
        # meta 6; dia com 5 só de segunda a quarta; abaixo de 5 só se não houver outro jeito
        falta6 = m.NewBoolVar("")
        falta5 = m.NewIntVar(0, 3, "")
        m.Add(trabalhando + falta6 + falta5 >= 6)
        m.Add(falta5 <= 3 * falta6)
        if dia_semana(d) <= 2:
            P(100, falta6)
        elif dia_semana(d) == 3:
            P(700, falta6)
        else:
            P(2500, falta6)
        P(5000, falta5)

    # ---------------- Cozinha ----------------
    coz = pessoas["Cozinha"]
    manha = [n for n, p in coz.items() if p.turno == "manha"]
    noite = [n for n, p in coz.items() if p.turno == "noite"]
    pares = [("Felix", "Samuel"), ("Rafael", "Miro"), ("Moura", "Arten"), ("Chef", "Andressa")]
    for d in ABERTOS:
        for a, c in [("Miro", "Rafael"), ("Miro", "Chef"), ("Rafael", "Chef"), ("Rafael", "Felix")]:
            m.Add(Fx("Cozinha", a, d) + Fx("Cozinha", c, d) <= 1)
        for a, c in pares:
            m.Add(Fx("Cozinha", a, d) + Fx("Cozinha", c, d) <= 1)
        folga_manha = sum(Fx("Cozinha", n, d) for n in manha)
        excesso = m.NewIntVar(0, 2, "")
        m.Add(folga_manha <= 2 + excesso)
        P(300, excesso)
        if dia_semana(d) == 6:
            m.Add(sum(Fx("Cozinha", n, d) for n in coz) <= 4)
            continue
        # cobertura: manhã 7, noite 6
        cob_m = sum(1 - Fx("Cozinha", n, d) for n in manha) + sum(Bx("Cozinha", n, d) for n in noite)
        cob_n = sum(1 - Fx("Cozinha", n, d) for n in noite) + sum(Bx("Cozinha", n, d) for n in manha)
        falta_m, falta_n = m.NewIntVar(0, 7, ""), m.NewIntVar(0, 6, "")
        m.Add(cob_m + falta_m >= 7)
        m.Add(cob_n + falta_n >= 6)
        P(3000, falta_m)
        P(3000, falta_n)
        # pares que se cobrem
        for a, c in pares:
            for x, y in ((a, c), (c, a)):
                v = m.NewBoolVar("")
                m.Add(Bx("Cozinha", y, d) + v >= Fx("Cozinha", x, d))
                P(400, v)
        # Daniela e Vinicius cobrem as folgas de Rony, Jair e Edna
        v = m.NewIntVar(0, 3, "")
        m.Add(Bx("Cozinha", "Daniela", d) + Bx("Cozinha", "Vinicius", d) + v >=
              sum(Fx("Cozinha", n, d) for n in ("Rony", "Jair", "Edna")))
        P(150, v)

    # distribuição das dobras na cozinha
    dobra_total = {n: sum(Bx("Cozinha", n, d) for d in semana_util) for n, p in coz.items() if p.dobra}
    for n, expr in dobra_total.items():
        P(10, expr)  # sem dobra desnecessária
    normais = [n for n in dobra_total if n not in ("Rafael", "Miro", "Chef")]
    mx, mn = m.NewIntVar(0, 31, ""), m.NewIntVar(0, 31, "")
    for n in normais:
        m.Add(dobra_total[n] <= mx)
        m.Add(dobra_total[n] >= mn)
    P(25, mx - mn)
    for n in ("Rafael", "Miro", "Chef"):
        v = m.NewIntVar(0, 31, "")
        m.Add(dobra_total[n] + v >= mx + 1)
        P(25, v)

    # ---------------- Refeitório ----------------
    for d in ABERTOS:
        m.Add(Fx("Refeitório", "Joelma", d) + Fx("Cozinha", "Rafael", d) <= 1)
        if dia_semana(d) == 5:
            P(30, Fx("Refeitório", "Joelma", d))

    m.Minimize(sum(peso * v for peso, v in pen))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = tempo
    solver.parameters.num_workers = 8
    st = solver.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise SystemExit("Não foi possível montar a escala com as regras obrigatórias.")

    # códigos por dia: X feriado, F folga, B dobra, T trabalho
    escala = {}
    for s in SETORES:
        escala[s.nome] = {}
        for p in s.pessoas:
            linha = {1: "X", **{d: "F" for d in FOLGAS_FIXAS}}
            for d in ABERTOS:
                k = (s.nome, p.nome, d)
                if solver.Value(f[k]):
                    linha[d] = "F"
                elif k in b and solver.Value(b[k]):
                    linha[d] = "B"
                else:
                    linha[d] = "T"
            escala[s.nome][p.nome] = linha
    return escala, solver.ObjectiveValue(), solver.StatusName(st)
