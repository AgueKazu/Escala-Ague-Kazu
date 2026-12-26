"""Confere a escala pronta regra por regra, sem usar nada do otimizador.

Devolve {setor: [pontos de atenção]}. Erro em regra obrigatória interrompe a geração.
"""

from datetime import datetime, timedelta

from modelo import ABERTOS, ANTES, DEZ, DOMINGO, FERIADOS, GERAIS, JAN, NOMES_DIA, SEMANA_VIRADA, SEMANAS, SETORES, TODOS, MANHA, d, dom, fixo, pares_dobradinha


def dt_(x):
    return f"{x:%d/%m} ({NOMES_DIA[x.weekday()].lower()})"


def lista(dias):
    return ", ".join(dt_(x) for x in dias) if dias else "nenhum dia"


def horario(p, cod, x):
    if cod in "FX":
        return None
    return p.dobra if cod == "B" else DOMINGO if dom(x) else p.horario


def cobertura_cozinha(e, x):
    s = next(s for s in SETORES if s.nome == "Cozinha")
    m = [p.nome for p in s.pessoas if p.horario == MANHA]
    n = [p.nome for p in s.pessoas if p.horario != MANHA]
    return (sum(e[a][x] != "F" for a in m) + sum(e[a][x] == "B" for a in n),
            sum(e[a][x] != "F" for a in n) + sum(e[a][x] == "B" for a in m))


def conferir(escala, meses=(12, 1)):
    """Confere o período todo; os pontos de atenção saem só dos meses pedidos."""
    ve = lambda x: x.month in meses  # noqa: E731
    at = {s.nome: [] for s in SETORES}
    E = lambda s, n, x: escala[s][n][x]  # noqa: E731

    for s in SETORES:
        feriado = []
        for p in s.pessoas:
            lin = escala[s.nome][p.nome]
            quem = f"{s.nome}/{p.nome}"
            assert all(lin[x] == "X" for x in FERIADOS) and all(lin[x] == "F" for x in GERAIS), quem
            for sem in SEMANAS:
                q = sum(lin[x] == "F" for x in sem)
                if p.nao_vem:
                    assert all(lin[x] == "F" for x in sem if x.weekday() in p.nao_vem), quem
                    assert not any(lin[x] == "F" for x in sem if x in ABERTOS and x.weekday() not in p.nao_vem and not dom(x)), quem
                else:
                    assert q == (3 if sem is SEMANA_VIRADA or (p.fds_livre and ANTES in sem) else 2), (quem, sem[0])
                assert sum(lin[x] == "B" for x in sem) <= 3, quem
            assert all(lin[x] == "F" for x in p.folgas_fixas) and all(lin[x] != "F" for x in p.trabalha_em), quem
            assert not p.domingo_dez or lin[d(7 * p.domingo_dez - 1, 12)] == "F", quem
            if not fixo(p):
                junto = [y for x, y in pares_dobradinha() if lin[x] == lin[y] == "F"]
                assert len(junto) == 1 and junto[0] in JAN, (quem, junto)
            seq = 0
            for x in TODOS:
                seq = seq + 1 if lin[x] in "TB" else 0
                assert seq <= 5, (quem, x)
            for mes, q in ((DEZ, 2 if p.mulher else 1), (JAN, 2 if p.mulher else 1)):
                ds = [x for x in mes if dom(x) and lin[x] == "F"]
                if p.fds_livre:
                    assert all(lin[x] == "F" for x in mes if x.weekday() >= 5 and x not in FERIADOS)
                else:
                    assert len(ds) == q, (quem, ds)
                    assert q == 1 or (ds[1] - ds[0]).days == 14, quem
            for x, y in zip(TODOS, TODOS[1:]):
                a, c = horario(p, lin[x], x), horario(p, lin[y], y)
                if a and c:
                    fim = datetime.fromisoformat(f"{x} {a[1]}")
                    ini = datetime.fromisoformat(f"{y} {c[0]}")
                    assert ini - fim >= timedelta(hours=11), (quem, x)
                if lin[x] == "B":
                    assert p.dobra and not dom(x) and x.weekday() not in p.sem_dobra, quem
            if not fixo(p) and ve(DEZ[0]):
                feriado += [f"{p.nome} {dt_(x)}" for x in (d(24, 12), d(26, 12)) if lin[x] == "F"]
        if feriado:
            at[s.nome].append("Folga colada no feriado de 25/12: " + ", ".join(feriado) + ".")

    uteis = [x for x in ABERTOS if not dom(x)]
    for s, a, c in (("Bar", "Rafael", "Vinicius"), ("Sushi", "Diogo", "Allan")):
        for x in ABERTOS:
            assert not (E(s, a, x) == "F" and E(s, c, x) == "F")
            if not dom(x):
                assert (E(s, a, x) == "F") == (E(s, c, x) == "B") and (E(s, c, x) == "F") == (E(s, a, x) == "B")
    assert E("Bar", "Vinicius", d(7, 12)) == E("Bar", "Vinicius", d(14, 12)) == "F"

    # Pia
    for x in uteis:
        assert sum(E("Pia", n, x) == "F" for n in escala["Pia"]) <= 1
        assert (E("Pia", "Ilma", x) == "F") == (E("Pia", "Daniel", x) == "B")
    so = [x for x in ABERTOS if ve(x) and dom(x) and sum(E("Pia", n, x) == "F" for n in escala["Pia"]) == 2]
    if so:
        partes = [f"{dt_(x)}, fica só {next(n for n in escala['Pia'] if E('Pia', n, x) != 'F')}" for x in so]
        at["Pia"].append("Domingo com uma pessoa só na pia: " + "; ".join(partes)
                         + ". Vem dos domingos de folga pedidos: dois para Ilma, dois para Claudia e um para Daniel.")

    # Salão
    e = escala["Salão"]
    curtos = {}
    for x in ABERTOS:
        assert not (e["Elaine"][x] == e["Marcos"][x] == "F") and not (e["Guilherme"][x] == e["Adriano"][x] == "F")
        q = sum(e[n][x] != "F" for n in e if dom(x) or n != "Juliana")
        if q < 5 and ve(x):
            curtos.setdefault(q, []).append(x)
    for q, ds in sorted(curtos.items()):
        ruins = [x for x in ds if x.weekday() > 3]
        jul = [x for x in ds if e["Juliana"][x] == "F"]
        at["Salão"].append(
            f"Dias com {q} pessoas no turno das 11:30: {lista(ds)}. "
            + (f"FORA de segunda a quinta: {lista(ruins)}. " if ruins else "Todos de segunda a quinta, como pedido. ")
            + (f"Juliana também folga em {lista(jul)}." if jul else "Em todos eles Juliana está na manhã."))
    mk = [x for x in ABERTOS if ve(x) and e["Marcos"][x] == "F" and x.weekday() <= 1]
    if mk:
        at["Salão"].append(f"Marcos folga em segunda ou terça: {lista(mk)} (evitar).")

    # Cozinha
    e = escala["Cozinha"]
    manha = [p.nome for p in SETORES[3].pessoas if p.horario == MANHA]
    fm, fn, tres = [], [], []
    for x in ABERTOS:
        fora = [n for n in manha if e[n][x] == "F"]
        for a, c in (("Miro", "Rafael"), ("Miro", "Chef"), ("Rafael", "Chef"), ("Rafael", "Felix")):
            assert not (e[a][x] == e[c][x] == "F"), (a, c, x)
        assert len(fora) <= 2 or (x.weekday() >= 5 and "Edna" in fora and len(fora) == 3), x
        if not ve(x):
            continue
        if len(fora) == 3:
            tres.append(f"{dt_(x)}: {', '.join(fora)}")
        if dom(x):
            continue
        m, n = cobertura_cozinha(e, x)
        if m < 7:
            fm.append((x, m))
        if n < 6:
            fn.append((x, n))
    for mes in (DEZ, JAN):
        assert sum(e["Miro"][x] == "F" for x in mes if x.weekday() == 0) == 2
    for nome, meta, f in (("manhã", 7, fm), ("noite", 6, fn)):
        if f:
            at["Cozinha"].append(f"Turno da {nome} abaixo de {meta} pessoas em {len(f)} dias: "
                                 + ", ".join(f"{dt_(x)} com {q}" for x, q in f) + ".")
    if tres:
        at["Cozinha"].append("3 da manhã de folga no mesmo dia (contando Edna, que nunca vem no fim de semana): " + "; ".join(tres) + ".")
    pesadas = [(n, sem[0]) for sem in SEMANAS for n in e if sum(e[n][x] == "B" for x in sem) == 3 and ve(sem[-1])]
    if pesadas:
        at["Cozinha"].append(
            f"Para manter 7 de manhã e 6 à noite, em {len(pesadas)} vezes alguém faz 3 dobras na mesma semana, o que dá perto de "
            "45 horas (acima de 44). Ninguém passa de 3. Confira com o contador se entra como hora extra ou banco de horas.")
    abre = {x: sum(e[n][x] == "T" for n in manha) for x in ABERTOS if not dom(x)}
    assert min(abre.values()) >= 2, abre
    poucos = [x for x in abre if abre[x] == 2 and ve(x)]
    at["Cozinha"].append("Quem dobra entra às 11:30, então das 08:00 às 11:30 a cozinha abre com menos gente: "
                         f"no mínimo 2 pessoas. Dias com só 2: {lista(poucos)}.")
    at["Cozinha"].append("Moura já não vem segunda e terça; o domingo do mês dele entra como folga a mais. Edna não vem sábado e "
                         "domingo, por isso tem uma folga a mais na semana de 30/11.")
    for nome_mes, mes in (("dezembro", DEZ), ("janeiro", JAN)):
        q = {n: sum(e[n][x] == "B" for x in mes) for n in e}
        maior = max((v, n) for n, v in q.items() if n not in ("Rafael", "Miro", "Chef"))
        menos = [f"{n} {q[n]}" for n in ("Rafael", "Miro", "Chef") if q[n] < maior[0]]
        if menos and ve(mes[0]):
            at["Cozinha"].append(f"Dobras em {nome_mes}: {' e '.join(menos)}, menos que {maior[1]} ({maior[0]}). "
                                 "O descanso de 11 horas limita quando cada um pode dobrar.")
    # Refeitório
    j = escala["Refeitório"]["Joelma"]
    junto = [x for x in ABERTOS if j[x] == e["Rafael"][x] == "F"]
    assert not junto, junto
    sab = [x for x in ABERTOS if ve(x) and j[x] == "F" and x.weekday() == 5]
    if sab:
        at["Refeitório"].append(f"Joelma folga em sábado: {lista(sab)} (evitar).")
    return at
