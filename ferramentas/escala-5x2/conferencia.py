"""Confere a escala pronta, regra por regra, de forma independente do otimizador.

Tipos de ocorrência:
- "Não atendida": regra ou meta que a escala não conseguiu cumprir.
- "Atenção": preferência não atendida (folgas seguidas, dia a evitar etc.).
- "Exceção prevista": situação já determinada pelas próprias regras.
"""

from itertools import combinations

from modelo import (
    COLETIVA, DIAS, DOMINGO_COLETIVO, DOMINGOS, FECHADO, TODOS_TRABALHAM, HORAS, LIMITE_SEMANAL_HORAS,
    META_COZINHA, META_SALAO, N, PARES_SEM_FOLGA_JUNTOS, PROIBIDO_EM_SEGUIDA, SEMANAS,
    dia_aberto, domingo, mes_do_dia,
)
from otimizador import forcada

DESCANSO = {"F", "FE"}


def fmt(i):
    return DIAS[i].strftime("%d/%m")


def conferir(escala):
    oc = []

    def add(tipo, setor, pessoa, i, regra, detalhe):
        oc.append({"tipo": tipo, "setor": setor, "pessoa": pessoa,
                   "data": fmt(i) if i is not None else "", "regra": regra, "detalhe": detalhe})

    add("Exceção prevista", "Todos", "Toda a equipe", DOMINGO_COLETIVO, "3 folgas na semana do Réveillon",
        "31/12 e 02/01 completam as 2 folgas; o domingo 03/01 é folga coletiva extra.")
    add("Exceção prevista", "Cozinha, Bar, Sushi", "", None, "Início da dobra",
        "A dobra começa às 11:45 e não cobre das 08:00 às 11:45.")

    for setor, pessoas in escala.items():
        for p, cod in pessoas.items():
            nome = p.nome
            for w, s in enumerate(SEMANAS):
                folgas = sum(cod[i] == "F" for i in s)
                fixas = sum(forcada(p, i) and i not in FECHADO for i in s)
                esperado = max(2, fixas)
                if folgas != esperado:
                    add("Não atendida", setor, nome, s[0], "Folgas na semana",
                        f"{folgas} folga(s) de {fmt(s[0])} a {fmt(s[-1])}; o certo é {esperado}.")
                elif fixas > 2 and p.nao_trabalha and DOMINGO_COLETIVO not in s:
                    add("Exceção prevista", setor, nome, s[0], "Folgas na semana",
                        f"{folgas} dias sem trabalho de {fmt(s[0])} a {fmt(s[-1])} por causa dos dias "
                        "fixos de ausência e da folga coletiva.")
                horas = sum(HORAS.get(cod[i], 0) for i in s)
                if horas > LIMITE_SEMANAL_HORAS + 1e-9:
                    add("Não atendida", setor, nome, s[0], "Limite de 44h semanais", f"{horas:.2f}h na semana.")
            seguidos = 0
            for i in range(N):
                seguidos = 0 if cod[i] in DESCANSO else seguidos + 1
                if seguidos == 6:
                    add("Não atendida", setor, nome, i, "Máximo de 5 dias seguidos", "6º dia seguido.")
                if i and (cod[i - 1], cod[i]) in PROIBIDO_EM_SEGUIDA:
                    add("Não atendida", setor, nome, i, "Descanso de 11h entre jornadas",
                        f"{cod[i - 1]} em {fmt(i - 1)} seguido de {cod[i]}.")
                if i and cod[i] == "F" and cod[i - 1] == "F" and not (forcada(p, i) and forcada(p, i - 1)):
                    add("Atenção", setor, nome, i, "Evitar folgas seguidas", f"Folga em {fmt(i - 1)} e {fmt(i)}.")
                if cod[i] == "F" and dia_aberto(i) and DIAS[i].weekday() in p.evitar_folga_semana:
                    add("Atenção", setor, nome, i, "Dia da semana a evitar", "Folga num dia a evitar.")
                if cod[i] == "D" and setor == "Cozinha" and not p.pode_dobrar:
                    add("Não atendida", setor, nome, i, "Não realiza dobra", "Escalado para dobra.")
                if cod[i] == "D" and DIAS[i].weekday() in p.sem_dobra_semana:
                    add("Não atendida", setor, nome, i, "Dobra proibida neste dia da semana", "Dobra.")
                if DIAS[i].weekday() in p.nao_trabalha and cod[i] not in DESCANSO:
                    add("Não atendida", setor, nome, i, "Dia em que não trabalha", "Escalado.")
            for i in TODOS_TRABALHAM:
                if cod[i] == "F" and not forcada(p, i):
                    add("Não atendida", setor, nome, i, "Dia em que todos trabalham", "Está de folga.")
            for i in p.domingos_fixos + p.folgas_obrigatorias:
                if cod[i] != "F":
                    add("Não atendida", setor, nome, i, "Folga fixa/obrigatória", "Não está de folga.")
            for i in p.evitar_folga:
                if cod[i] == "F":
                    add("Atenção", setor, nome, i, "Data a evitar", "Folga numa data a evitar.")
            if 6 not in p.nao_trabalha:
                for mes, doms in DOMINGOS.items():
                    rot = "dez" if mes == 12 else "jan"
                    folgas = [i for i in doms if cod[i] == "F"]
                    prev = p.domingos_previstos(mes)
                    base = 2 if p.mulher else 1
                    if len(folgas) != prev:
                        motivo = (" Segunda e terça já são as 2 folgas semanais: um domingo daria 3 folgas na semana."
                                  if p.nao_trabalha else "")
                        add("Não atendida", setor, nome, None, f"Domingos de folga ({rot})",
                            f"{len(folgas)} domingo(s); o previsto é {prev}.{motivo}")
                    elif prev > base:
                        add("Exceção prevista", setor, nome, None, f"Domingos de folga ({rot})",
                            f"{prev} domingos: 03/01 coletivo + domingo fixo "
                            f"({', '.join(fmt(i) for i in folgas)}).")
                    if p.mulher and any(b - a == 7 for a, b in zip(folgas, folgas[1:])):
                        add("Atenção", setor, nome, None, f"Domingos quinzenais ({rot})",
                            f"Domingos seguidos: {', '.join(fmt(i) for i in folgas)}.")
            if p.segundas_folga_mes:
                for mes in (12, 1):
                    seg = sum(1 for i in range(N) if DIAS[i].weekday() == 0 and dia_aberto(i)
                              and DIAS[i].month == mes and cod[i] == "F")
                    if seg != p.segundas_folga_mes:
                        add("Não atendida", setor, nome, None, "Segundas de folga no mês",
                            f"{seg} segunda(s) em {'dez' if mes == 12 else 'jan'}; o certo é {p.segundas_folga_mes}.")

    # Regras diárias por setor
    for i in range(N):
        if not dia_aberto(i):
            continue
        fim_semana = DIAS[i].weekday() >= 4
        for setor in ("Bar", "Sushi"):
            ps = list(escala[setor])
            cods = [escala[setor][p][i] for p in ps]
            if cods.count("F") == 2:
                add("Não atendida", setor, "", i, "Folgas simultâneas", "Os dois de folga.")
            elif cods.count("F") == 1 and not domingo(i) and "D" not in cods:
                add("Não atendida", setor, "", i, "Cobertura por dobra", "Folga sem dobra do colega.")
        for setor, pares in PARES_SEM_FOLGA_JUNTOS.items():
            por = {p.nome: p for p in escala[setor]}
            for a, b in pares:
                if escala[setor][por[a]][i] == "F" and escala[setor][por[b]][i] == "F":
                    add("Não atendida", setor, f"{a} e {b}", i, "Não folgar juntos", "Folga no mesmo dia.")
        sal = escala["Salão"]
        almoco = sum(c[i] not in DESCANSO for c in sal.values())
        jantar = sum(c[i] not in DESCANSO for p, c in sal.items() if p.papel == "salao")
        if min(almoco, jantar) < META_SALAO:
            add("Não atendida" if fim_semana else "Atenção", "Salão", "", i, "Mínimo de 5 por período",
                f"Almoço {almoco}, jantar {jantar}" + ("" if fim_semana else " (seg a qui: redução aceita)."))
        coz = escala["Cozinha"]
        por = {p.nome: p for p in coz}
        manha = [p for p in coz if p.papel == "manha"]
        noite = [p for p in coz if p.papel == "noite"]
        fm = sum(coz[p][i] == "F" for p in manha)
        if fm >= 3:
            add("Atenção", "Cozinha", "", i, "Até 2 folgas na manhã",
                f"{fm} da manhã fora (inclui ausências fixas de Edna/Moura).")
        trio = [n for n in ("Rafael", "Miro", "Chef") if coz[por[n]][i] == "F"]
        if len(trio) == 3:
            add("Não atendida", "Cozinha", "Rafael, Miro e Chef", i, "Trio de folga", "Os três de folga.")
        elif len(trio) == 2:
            add("Atenção", "Cozinha", " e ".join(trio), i, "Presença de 2 do trio", "Dois do trio de folga.")
        em = sum(coz[p][i] not in DESCANSO for p in manha) + sum(coz[p][i] == "D" for p in noite)
        en = sum(coz[p][i] not in DESCANSO for p in noite) + sum(coz[p][i] == "D" for p in manha)
        defm, defn = max(0, META_COZINHA["manha"] - em), max(0, META_COZINHA["noite"] - en)
        if defm or defn:
            add("Não atendida", "Cozinha", "", i, "Déficit operacional",
                f"Manhã {em}/7, noite {en}/6 (faltam {defm + defn})."
                + (" Domingo é turno único, sem dobra." if domingo(i) else " Sem mais dobras possíveis (limite de 44h, descanso de 11h ou restrição)."))
        pia = escala["Pia"]
        ilma, claudia, daniel = list(pia)
        ci, cc, cd = pia[ilma][i], pia[claudia][i], pia[daniel][i]
        if not domingo(i):
            if ci == "F" and cd == "F":
                add("Não atendida", "Pia", "Ilma e Daniel", i, "Cobertura da manhã", "Manhã descoberta.")
            if cc == "F" and cd == "F":
                add("Não atendida", "Pia", "Claudia e Daniel", i, "Cobertura da noite", "Noite descoberta.")
        elif [ci, cc, cd].count("F") >= 2:
            add("Atenção", "Pia", "", i, "Domingo com 1 pessoa",
                "Só 1 na pia no domingo (Ilma e Claudia têm 2 domingos e Daniel 1 por mês).")
        jo = next(iter(escala["Refeitório"].values()))
        if jo[i] == "F":
            add("Atenção", "Refeitório", "Joelma", i, "Cobertura do refeitório", "Cobertura a definir.")
            if coz[por["Rafael"]][i] == "F":
                add("Não atendida", "Refeitório", "Joelma", i, "Não folgar com Rafael (cozinha)", "Mesmo dia.")
    ordem = {"Não atendida": 0, "Atenção": 1, "Exceção prevista": 2}
    oc.sort(key=lambda o: ordem[o["tipo"]])
    return oc
