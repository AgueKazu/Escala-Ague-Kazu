"""Escolhe folgas e dobras com o OR-Tools (CP-SAT), um setor por vez.

O que é obrigatório vira restrição; o que é "evitar" ou pode não caber vira penalidade.
Códigos: F folga, B dobra, T trabalho, X feriado.
"""

from itertools import combinations

from ortools.sat.python import cp_model

from modelo import ABERTOS, ANTES, DEZ, FERIADOS, GERAIS, JAN, SEMANA_VIRADA, SEMANAS, SETORES, TODOS, UM, MANHA, d, dom, fixo, pares_dobradinha


def resolver(setor, escala, tempo, dobradinhas):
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
        for x in p.trabalha_em:
            m.Add(f[n, x] == 0)
        for x in ABERTOS:
            if x.weekday() in p.nao_vem:
                m.Add(f[n, x] == 1)

        for sem in SEMANAS:
            tot = sum(f[n, x] for x in sem)
            if p.nao_vem:  # Moura: os dois dias que não vem são as folgas; o domingo do mês é a mais
                pass
            elif sem is SEMANA_VIRADA:  # 31/12 e 02/01 são as duas da semana; 03/01 é o domingo do mês
                m.Add(tot == 3)
            else:
                m.Add(tot == (3 if p.fds_livre and ANTES in sem else 2))
            if p.dobra:
                m.Add(sum(b[n, x] for x in sem) <= 3)
                P(25, nova(sum(b[n, x] for x in sem) - 2))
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
            if p.domingo_dez:
                m.Add(f[n, d(6 + 7 * (p.domingo_dez - 1), 12)] == 1)
            for x in (10, 17, 24, 31):
                m.Add(f[n, d(x, 1)] == 0)
            if p.nao_vem:  # nenhuma folga além dos dias fixos e do domingo do mês
                for x in ABERTOS:
                    if x.weekday() not in p.nao_vem and not dom(x):
                        m.Add(f[n, x] == 0)

        # dobradinha (duas folgas seguidas): a mesma quantidade por mês para todos
        if not fixo(p):
            for mes in (DEZ, JAN):
                junto = []
                for x, y in pares_dobradinha():
                    if y in mes:
                        v = m.NewBoolVar("")
                        m.Add(v >= f[n, x] + f[n, y] - 1)
                        m.Add(v <= f[n, x])
                        m.Add(v <= f[n, y])
                        junto.append(v)
                if dobradinhas is None:  # cenário "só quando não tem jeito"
                    P(5000, sum(junto))
                else:
                    m.Add(sum(junto) == dobradinhas[mes is JAN])
            P(15, f[n, d(1, 12)] + f[n, d(4, 1)])  # emenda em folga geral
            P(20, f[n, d(24, 12)] + f[n, d(26, 12)])
            for x in TODOS[:-2]:  # preferir folgas espalhadas na semana
                P(2, nova(f[n, x] + f[n, x + 2 * UM] - 1))

        # 11h entre jornadas: dobra até 23:00 e entrada às 08:00 não pode
        if p.horario == MANHA:
            for x in TODOS[:-1]:
                if not dom(x + UM) and x + UM not in FERIADOS:
                    m.Add(b[n, x] <= f[n, x + UM] + b[n, x + UM])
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
            m.Add(fora_m <= 3)
            P(300 if x.weekday() >= 5 else 500, nova(fora_m - 2))
            if dom(x):
                todos = sum(f[n, x] for n in nomes)
                P(80, nova(todos - 4, 13))
                P(200, nova(todos - 5, 13))
                continue
            # quem dobra entra às 11:30: alguém da manhã precisa abrir a cozinha às 08:00
            abre = sum(1 - f[n, x] - b[n, x] for n in manha)
            m.Add(abre >= 2)
            P(400, nova(3 - abre))
            falta_m = nova(fora_m - sum(b[n, x] for n in noite), 7)
            falta_n = nova(sum(f[n, x] - 0 for n in noite) - sum(b[n, x] for n in manha), 6)
            for v in (falta_m, falta_n):
                P(1000, v)
                P(1500, nova(v - 1, 7))
        for mes in (DEZ, JAN):
            tot = {n: sum(b[n, x] for x in mes) for n in nomes}
            for n in nomes:
                P(20, tot[n])  # nada de dobra sem necessidade
            for grupo in (manha, noite):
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
    s.parameters.num_workers = 8
    s.parameters.random_seed = 7
    st = s.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise SystemExit(f"{setor.nome}: as regras obrigatórias não cabem juntas ({s.StatusName(st)}, dobradinhas={dobradinhas}).")
    print(f"dobradinhas={dobradinhas} · {setor.nome}: {s.StatusName(st)} · penalidade {s.ObjectiveValue():.0f} · limite {s.BestObjectiveBound():.0f}")
    return {n: {x: "X" if x in FERIADOS else "F" if s.Value(f[n, x]) else "B" if s.Value(b[n, x]) else "T"
                for x in TODOS} for n in nomes}


def montar_escala(dobradinhas=(0, 1), tempo_cozinha=300):
    escala = {}
    for s in SETORES:
        escala[s.nome] = resolver(s, escala, tempo_cozinha if s.nome == "Cozinha" else 60, dobradinhas)
    return escala
