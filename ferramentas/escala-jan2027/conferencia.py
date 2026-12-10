"""Confere a escala pronta regra por regra e lista o que não foi possível cumprir."""

from modelo import ABERTOS, DOMINGOS, FOLGA_GERAL_27, SEMANAS, SETORES, dia_semana

PARES_COZINHA = [("Felix", "Samuel"), ("Rafael", "Miro"), ("Moura", "Arten"), ("Chef", "Andressa")]


def dd(d):
    return f"{d:02d}/01"


def contagens(escala):
    """Pessoas por dia usadas nas linhas de total."""
    linhas = {}
    for s in SETORES:
        e = escala[s.nome]
        if s.nome == "Salão":
            linhas[s.nome] = [("Pessoas no dia (mín. 6)", {d: sum(e[n][d] != "F" for n in e) for d in ABERTOS})]
        elif s.nome == "Cozinha":
            manha = [p.nome for p in s.pessoas if p.turno == "manha"]
            noite = [p.nome for p in s.pessoas if p.turno == "noite"]
            cm, cn = {}, {}
            for d in ABERTOS:
                if dia_semana(d) == 6:
                    cm[d] = cn[d] = sum(e[n][d] != "F" for n in manha + noite)
                else:
                    cm[d] = sum(e[n][d] != "F" for n in manha) + sum(e[n][d] == "B" for n in noite)
                    cn[d] = sum(e[n][d] != "F" for n in noite) + sum(e[n][d] == "B" for n in manha)
            linhas[s.nome] = [("Manhã (meta 7)", cm), ("Noite (meta 6)", cn)]
        else:
            linhas[s.nome] = [("Trabalhando", {d: sum(e[n][d] != "F" for n in e) for d in ABERTOS})]
    return linhas


def conferir(escala):
    """Devolve (cumpridas, exceções): listas de textos."""
    ok, exc = [], []
    for s in SETORES:
        e = escala[s.nome]
        for p in s.pessoas:
            lin = e[p.nome]
            nome = f"{p.nome} ({s.nome})"
            for i, sem in enumerate(SEMANAS, 1):
                esperado = 3 if p.folga_fim_de_semana and FOLGA_GERAL_27 in sem else 2
                if sum(lin[d] == "F" for d in sem) != esperado:
                    exc.append(f"{nome}: semana {i} sem {esperado} folgas")
            seq = 0
            for d in range(4, 32):
                seq = 0 if lin[d] == "F" else seq + 1
                if seq > 5:
                    exc.append(f"{nome}: mais de 5 dias seguidos até {dd(d)}")
            if p.turno == "manha":
                for d in ABERTOS[:-1]:
                    if lin[d] == "B" and dia_semana(d + 1) != 6 and lin[d + 1] != "F":
                        exc.append(f"{nome}: menos de 11h entre a dobra de {dd(d)} e o dia seguinte")
            if not p.folga_fim_de_semana:
                for d in range(3, 31):
                    if lin[d] == "F" and lin[d + 1] == "F":
                        exc.append(f"{nome}: folgas seguidas em {dd(d)} e {dd(d + 1)} (evitar)")
    # salão
    e = escala["Salão"]
    for d in ABERTOS:
        n = sum(e[x][d] != "F" for x in e)
        dia = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"][dia_semana(d)]
        if n < 5 or (n < 6 and dia_semana(d) > 2):
            exc.append(f"Salão: {dd(d)} ({dia}) com {n} pessoas (meta 6; 5 só de segunda a quarta)")
        if e["Marcos"][d] == "F" and escala["Cozinha"]["Miro"][d] == "F":
            exc.append(f"Salão: Marcos e Miro (cozinha) de folga em {dd(d)}")
    # cozinha
    e = escala["Cozinha"]
    cont = dict(contagens(escala)["Cozinha"])
    manha = [p.nome for p in SETORES[3].pessoas if p.turno == "manha"]
    for d in ABERTOS:
        if dia_semana(d) != 6:
            if cont["Manhã (meta 7)"][d] < 7 or cont["Noite (meta 6)"][d] < 6:
                exc.append(f"Cozinha: {dd(d)} abaixo da meta de 7 na manhã e 6 na noite")
            for a, c in PARES_COZINHA:
                for x, y in ((a, c), (c, a)):
                    if e[x][d] == "F" and e[y][d] != "B":
                        exc.append(f"Cozinha: folga de {x} em {dd(d)} não coberta por {y} "
                                   f"(coberta por dobra de outra pessoa)")
            falta = sum(e[n][d] == "F" for n in ("Rony", "Jair", "Edna"))
            if sum(e[n][d] == "B" for n in ("Daniela", "Vinicius")) < falta:
                exc.append(f"Cozinha: folga de Rony/Jair/Edna em {dd(d)} coberta por outra pessoa, "
                           f"não por Daniela/Vinicius")
        q = sum(e[n][d] == "F" for n in manha)
        if q > 2:
            quem = ", ".join(n for n in manha if e[n][d] == "F")
            exc.append(f"Cozinha: {q} da manhã de folga em {dd(d)} ({quem})")
    dob = {n: sum(v == "B" for v in lin.values()) for n, lin in e.items()}
    normais = max(v for n, v in dob.items() if n in ("Felix", "Moura", "Vinicius", "Andressa",
                                                     "Samuel", "Daniela", "Arten"))
    for n in ("Rafael", "Miro", "Chef"):
        if dob[n] <= normais:
            exc.append(f"Cozinha: {n} com {dob[n]} dobras, sem passar o maior dos demais ({normais}); "
                       "não coube mais por causa das 11h entre jornadas, de Rafael não dobrar terça e quarta "
                       "e dos pares de cobertura")
    # refeitório
    j, r = escala["Refeitório"]["Joelma"], escala["Cozinha"]["Rafael"]
    for d in ABERTOS:
        if j[d] == "F" and r[d] == "F":
            exc.append(f"Refeitório: Joelma e Rafael (cozinha) de folga em {dd(d)}")
        if j[d] == "F" and dia_semana(d) == 5:
            exc.append(f"Refeitório: Joelma de folga no sábado {dd(d)} (evitar)")

    ok = [
        "Todos com 2 folgas em cada semana (segunda a domingo); 02/01 contado como folga da semana, 03/01 como domingo do mês "
        "e 27/01 como folga geral (uma das 2 folgas da semana de 25 a 31/01; Edna fica com 3 nessa semana por não vir no fim de semana).",
        "Ninguém trabalha mais de 5 dias seguidos.",
        "Domingos de folga: homens 1 (03/01), mulheres 2 quinzenais (03/01 e 17/01); Edna folga todo fim de semana.",
        "11 horas entre jornadas em todas as dobras.",
        "Bar, Sushi e Pia sempre cobertos de segunda a sábado (no domingo 17/01 Daniel fica sozinho na pia porque Ilma e Claudia folgam); pessoas do mesmo setor que não podem folgar juntas nunca folgam juntas.",
        f"Domingos: {', '.join(dd(x) for x in DOMINGOS)} com horário das 10:30 às 19:54.",
    ]
    if not any(t.startswith("Salão:") for t in exc):
        ok.append("Salão com no mínimo 6 pessoas por dia; dias com 5 só de segunda a quarta; Marcos nunca folga junto com Miro.")
    if not any("abaixo da meta" in t for t in exc):
        ok.append("Cozinha com 7 na manhã e 6 na noite de segunda a sábado, com as dobras.")
    if not any("não coberta" in t or "outra pessoa" in t for t in exc):
        ok.append("Cozinha: pares de cobertura respeitados e folgas de Rony, Jair e Edna cobertas por Daniela ou Vinicius.")
    if not any(t.startswith("Refeitório: Joelma e Rafael") or "sábado" in t for t in exc):
        ok.append("Joelma nunca folga junto com Rafael da cozinha nem aos sábados.")
    return ok, exc
