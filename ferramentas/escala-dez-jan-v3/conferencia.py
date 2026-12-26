"""Confere a escala pronta regra por regra, sem usar nada do otimizador.

Devolve {setor: [pontos de atenção]}. Erro em regra obrigatória interrompe a geração.
"""

from datetime import datetime, timedelta

from modelo import ABERTOS, ANTES, DEZ, DOMINGO, FERIADOS, GERAIS, JAN, NOMES_DIA, PEDIDOS, SEMANA_VIRADA, SEMANAS, SETORES, TODOS, MANHA, d, dom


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
        extras, seguidas = [], []
        for p in s.pessoas:
            lin = escala[s.nome][p.nome]
            quem = f"{s.nome}/{p.nome}"
            assert all(lin[x] == "X" for x in FERIADOS) and all(lin[x] == "F" for x in GERAIS), quem
            for sem in SEMANAS:
                q = sum(lin[x] == "F" for x in sem)
                if sem is SEMANA_VIRADA:
                    assert q in (2, 3), quem
                    extras += [f"{p.nome} {dt_(x)}" for x in sem if lin[x] == "F" and x not in GERAIS and ve(x)]
                else:
                    assert q == (3 if p.fds_livre and (ANTES in sem or d(27, 1) in sem) else 2), (quem, sem[0])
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
                if lin[x] == "F" and lin[y] == "F" and x != d(2, 1) and not p.fds_livre and ve(y):
                    seguidas.append(f"{p.nome} em {x:%d} e {y:%d/%m}")
                if lin[x] == "B":
                    assert p.dobra and not dom(x) and x.weekday() not in p.sem_dobra, quem
        if extras:
            at[s.nome].append(
                f"3ª folga na semana de 28/12 a 03/01: {', '.join(extras)}. Como 02 e 03/01 já são as duas folgas da "
                "semana, sem essa folga a pessoa trabalharia mais de 5 dias seguidos até 31/12.")
        if seguidas:
            at[s.nome].append("Folgas em dias seguidos que não deu para evitar: " + "; ".join(seguidas) + ".")

    for s_, n_, x, folga in PEDIDOS:
        assert (E(s_, n_, x) == "F") == folga, (s_, n_, x)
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
    fm, fn, tres, sem_par = [], [], [], []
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
        for a, c in (("Felix", "Samuel"), ("Samuel", "Felix"), ("Rafael", "Miro"), ("Miro", "Rafael")):
            if e[a][x] == "F" and e[c][x] != "B":
                sem_par.append(f"{a} {dt_(x)}")
    for mes in (DEZ, JAN):
        assert sum(e["Miro"][x] == "F" for x in mes if x.weekday() == 0) == 2
    for nome, meta, f in (("manhã", 7, fm), ("noite", 6, fn)):
        if f:
            at["Cozinha"].append(f"Turno da {nome} abaixo de {meta} pessoas em {len(f)} {"dia" if len(f) == 1 else "dias"}: "
                                 + ", ".join(f"{dt_(x)} com {q}" for x, q in f) + ".")
    if tres:
        at["Cozinha"].append("3 da manhã de folga no mesmo dia (contando Edna, que nunca vem no fim de semana): " + "; ".join(tres) + ".")
    if sem_par:
        at["Cozinha"].append("Folga que o par não cobriu: " + ", ".join(sem_par) + ".")
    for nome_mes, mes in (("dezembro", DEZ), ("janeiro", JAN)):
        q = {n: sum(e[n][x] == "B" for x in mes) for n in e}
        maior = max((v, n) for n, v in q.items() if n not in ("Rafael", "Miro", "Chef"))
        menos = [f"{n} {q[n]}" for n in ("Rafael", "Miro", "Chef") if q[n] < maior[0]]
        if menos and ve(mes[0]):
            at["Cozinha"].append(f"Dobras em {nome_mes}: {' e '.join(menos)}, menos que {maior[1]} ({maior[0]}).")
    pesadas = {}
    for p in SETORES[3].pessoas:
        for sem in SEMANAS:
            q = sum(e[p.nome][x] == "B" for x in sem if ve(x))
            if q >= 3:
                pesadas[p.nome] = pesadas.get(p.nome, 0) + 1
    if pesadas:
        at["Cozinha"].append("Semanas com 3 dobras ou mais, que podem passar de 44 horas: "
                             + ", ".join(f"{n} {q}" for n, q in pesadas.items()) + " (número de semanas no período).")
    # Refeitório
    j = escala["Refeitório"]["Joelma"]
    junto = [x for x in ABERTOS if j[x] == e["Rafael"][x] == "F"]
    assert not junto, junto
    sab = [x for x in ABERTOS if ve(x) and j[x] == "F" and x.weekday() == 5]
    if sab:
        at["Refeitório"].append(f"Joelma folga em sábado: {lista(sab)} (evitar).")
    return at
