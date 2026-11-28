"""Monta a escala com um otimizador de restrições (OR-Tools CP-SAT).

Regras obrigatórias viram restrições fixas (o otimizador não pode quebrar).
Preferências e metas de cobertura viram "pontos de problema" que ele minimiza,
com pesos que seguem a ordem de prioridade do pedido.
"""

from itertools import combinations

from ortools.sat.python import cp_model

from modelo import (
    COLETIVA, DIAS, DOMINGOS, FECHADO, TODOS_TRABALHAM, HORAS, LIMITE_SEMANAL_HORAS, META_COZINHA,
    META_SALAO, N, PARES_SEM_FOLGA_JUNTOS, PROIBIDO_EM_SEGUIDA, SEMANAS, dia_aberto,
    domingo, mes_do_dia,
)

# Pesos (quanto maior, mais importante)
P_DOMINGO = 3000
P_EVITAR_DATA = 400
P_COBERTURA_PIA = 600
P_MIRO_SEGUNDAS = 400
P_MANHA_3_FOLGAS = 150
P_COB_FIM_SEMANA = 200
P_COB_SEMANA = 50
P_FOLGAS_SEGUIDAS = 40
P_DOMINGO_SEGUIDO = 250
P_EVITAR_DIA_SEMANA = 25
P_EQUILIBRIO_DOBRAS = 20
P_DUPLA_DO_TRIO = 40
P_DOBRA = 3


def forcada(p, i):
    return (i in COLETIVA or DIAS[i].weekday() in p.nao_trabalha
            or i in p.domingos_fixos or i in p.folgas_obrigatorias)


def codigos_trabalho(p, setor, i):
    if domingo(i):
        return ["DOM"]
    if setor in ("Bar", "Sushi"):
        return [p.sigla, "D"]
    if setor == "Cozinha":
        dobra = p.pode_dobrar and DIAS[i].weekday() not in p.sem_dobra_semana
        return [p.sigla] + (["D"] if dobra else [])
    if p.papel == "pia_cobertura":
        return ["N", "CM", "CN"]
    return [p.sigla]


class Modelo:
    def __init__(self, setor, pessoas):
        self.setor = setor
        self.pessoas = pessoas
        self.m = cp_model.CpModel()
        self.x = {}  # (pessoa, dia, código) -> BoolVar
        self.custo = []
        for p in pessoas:
            for i in range(N):
                if i in FECHADO:
                    opcoes = ["FE"]
                elif forcada(p, i):
                    opcoes = ["F"]
                else:
                    opcoes = ([] if i in TODOS_TRABALHAM else ["F"]) + codigos_trabalho(p, setor, i)
                vs = []
                for c in opcoes:
                    v = self.m.NewBoolVar(f"{p.nome}_{i}_{c}")
                    self.x[p, i, c] = v
                    vs.append(v)
                self.m.AddExactlyOne(vs)
            self._regras_pessoais(p)

    # ------------------------------------------------------------------ util
    def v(self, p, i, c):
        return self.x.get((p, i, c), 0)

    def folga(self, p, i):
        return self.v(p, i, "F")

    def descanso(self, p, i):
        return self.v(p, i, "F") + self.v(p, i, "FE")

    def trabalha(self, p, i):
        return sum(v for (q, j, c), v in self.x.items() if q == p and j == i and c not in ("F", "FE"))

    def e(self, *termos):
        """Variável que vale 1 quando todos os termos (booleanos) valem 1."""
        b = self.m.NewBoolVar("")
        self.m.AddBoolAnd(termos).OnlyEnforceIf(b)
        self.m.AddBoolOr([t.Not() for t in termos]).OnlyEnforceIf(b.Not())
        return b

    def desvio(self, expr, alvo, peso):
        d = self.m.NewIntVar(0, 50, "")
        self.m.Add(d >= expr - alvo)
        self.m.Add(d >= alvo - expr)
        self.custo.append(peso * d)
        return d

    def falta(self, expr, alvo, peso):
        """Pontua a falta em relação à meta; a 2ª pessoa faltante pesa o dobro (espalha as faltas)."""
        d = self.m.NewIntVar(0, 50, "")
        self.m.Add(d >= alvo - expr)
        d2 = self.m.NewIntVar(0, 50, "")
        self.m.Add(d2 >= alvo - 1 - expr)
        self.custo.append(peso * d + peso * d2)
        return d

    # ------------------------------------------------------- regras pessoais
    def _regras_pessoais(self, p):
        m = self.m
        for s in SEMANAS:
            forcadas = sum(1 for i in s if forcada(p, i) and i not in FECHADO)
            m.Add(sum(self.folga(p, i) for i in s) == max(2, forcadas))
            horas = sum(int(HORAS[c] * 100) * v for (q, i, c), v in self.x.items()
                        if q == p and i in s and c in HORAS)
            m.Add(horas <= LIMITE_SEMANAL_HORAS * 100)
        # no máximo 5 dias seguidos de trabalho
        for ini in range(N - 5):
            m.Add(sum(self.descanso(p, i) for i in range(ini, ini + 6)) >= 1)
        # 11h de descanso entre jornadas
        for i in range(N - 1):
            for a, b in PROIBIDO_EM_SEGUIDA:
                va, vb = self.x.get((p, i, a)), self.x.get((p, i + 1, b))
                if va is not None and vb is not None:
                    m.Add(va + vb <= 1)
        # domingos de folga no mês
        for mes, doms in DOMINGOS.items():
            if 6 in p.nao_trabalha:
                continue
            self.desvio(sum(self.folga(p, i) for i in doms), p.domingos_previstos(mes), P_DOMINGO)
            if p.mulher:
                for a, b in zip(doms, doms[1:]):
                    if not (forcada(p, a) and forcada(p, b)):
                        self.custo.append(P_DOMINGO_SEGUIDO * self.e(self.folga(p, a), self.folga(p, b)))
        if p.mulher and 6 not in p.nao_trabalha:  # 27/12 e 03/01 seguidos
            a, b = DOMINGOS[12][-1], DOMINGOS[1][0]
            if (p, a, "F") in self.x:
                self.custo.append(P_DOMINGO_SEGUIDO * self.x[p, a, "F"])
        # folgas seguidas
        for i in range(1, N):
            if forcada(p, i) and forcada(p, i - 1):
                continue
            fa, fb = self.x.get((p, i - 1, "F")), self.x.get((p, i, "F"))
            if fa is not None and fb is not None:
                self.custo.append(P_FOLGAS_SEGUIDAS * self.e(fa, fb))
        for i in p.evitar_folga:
            self.custo.append(P_EVITAR_DATA * self.folga(p, i))
        for i in range(N):
            if dia_aberto(i) and DIAS[i].weekday() in p.evitar_folga_semana:
                self.custo.append(P_EVITAR_DIA_SEMANA * self.folga(p, i))
        if p.segundas_folga_mes:
            for mes in (12, 1):
                seg = [i for i in range(N) if DIAS[i].weekday() == 0 and dia_aberto(i)
                       and mes_do_dia(i) == mes and DIAS[i].month == mes]
                self.desvio(sum(self.folga(p, i) for i in seg), p.segundas_folga_mes, P_MIRO_SEGUNDAS)

    # -------------------------------------------------------- regras comuns
    def pares_sem_folga_juntos(self):
        por = {p.nome: p for p in self.pessoas}
        for a, b in PARES_SEM_FOLGA_JUNTOS.get(self.setor, []):
            for i in range(N):
                if dia_aberto(i):
                    self.m.Add(self.folga(por[a], i) + self.folga(por[b], i) <= 1)

    def equilibrar_dobras(self, grupo, peso=P_EQUILIBRIO_DOBRAS):
        if len(grupo) < 2:
            return {}
        maxs = {}
        for mes in (12, 1):
            tot = [sum(self.v(p, i, "D") for i in range(N) if mes_do_dia(i) == mes) for p in grupo]
            mx, mn = self.m.NewIntVar(0, 40, ""), self.m.NewIntVar(0, 40, "")
            self.m.AddMaxEquality(mx, tot)
            self.m.AddMinEquality(mn, tot)
            self.custo.append(peso * (mx - mn))
            maxs[mes] = (mx, mn)
        return maxs

    def resolver(self, segundos=90):
        self.m.Minimize(sum(self.custo))
        s = cp_model.CpSolver()
        s.parameters.max_time_in_seconds = segundos
        s.parameters.num_workers = 8
        s.parameters.random_seed = 7
        st = s.Solve(self.m)
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise RuntimeError(f"{self.setor}: sem solução ({s.StatusName(st)})")
        escala = {}
        for p in self.pessoas:
            escala[p] = [next(c for (q, j, c), v in self.x.items() if q == p and j == i and s.Value(v))
                         for i in range(N)]
        return escala, s.ObjectiveValue(), s.StatusName(st)


# ---------------------------------------------------------------------------
# Setores
# ---------------------------------------------------------------------------
def dupla(setor, pessoas):
    """Bar e Sushi: nunca os dois de folga; quem fica faz dobra (exceto domingo)."""
    md = Modelo(setor, pessoas)
    a, b = pessoas
    for i in range(N):
        if not dia_aberto(i):
            continue
        md.m.Add(md.folga(a, i) + md.folga(b, i) <= 1)
        if not domingo(i):
            md.m.Add(md.v(b, i, "D") == md.folga(a, i))
            md.m.Add(md.v(a, i, "D") == md.folga(b, i))
    md.equilibrar_dobras(pessoas, 50)
    return md.resolver(60)


def salao(pessoas):
    md = Modelo("Salão", pessoas)
    md.pares_sem_folga_juntos()
    for i in range(N):
        if not dia_aberto(i):
            continue
        peso = P_COB_FIM_SEMANA if DIAS[i].weekday() >= 4 else P_COB_SEMANA
        almoco = sum(md.trabalha(p, i) for p in pessoas)
        jantar = sum(md.trabalha(p, i) for p in pessoas if p.papel == "salao")
        md.falta(almoco, META_SALAO, peso)
        md.falta(jantar, META_SALAO, peso)
    return md.resolver(90)


def cozinha(pessoas):
    md = Modelo("Cozinha", pessoas)
    md.pares_sem_folga_juntos()
    manha = [p for p in pessoas if p.papel == "manha"]
    noite = [p for p in pessoas if p.papel == "noite"]
    por = {p.nome: p for p in pessoas}
    trio = [por[n] for n in ("Rafael", "Miro", "Chef")]
    for i in range(N):
        if not dia_aberto(i):
            continue
        md.m.Add(sum(md.folga(p, i) for p in trio) <= 2)
        for a, b in combinations(trio, 2):
            fa, fb = md.x.get((a, i, "F")), md.x.get((b, i, "F"))
            if fa is not None and fb is not None:
                md.custo.append(P_DUPLA_DO_TRIO * md.e(fa, fb))
        folgas_m = sum(md.folga(p, i) for p in manha)
        exc = md.m.NewIntVar(0, 7, "")
        md.m.Add(exc >= folgas_m - 2)
        md.custo.append(P_MANHA_3_FOLGAS * exc)
        ef_m = sum(md.trabalha(p, i) for p in manha) + sum(md.v(p, i, "D") for p in noite)
        ef_n = sum(md.trabalha(p, i) for p in noite) + sum(md.v(p, i, "D") for p in manha)
        peso = P_COB_FIM_SEMANA if DIAS[i].weekday() >= 4 else P_COB_SEMANA
        md.falta(ef_m, META_COZINHA["manha"], peso)
        md.falta(ef_n, META_COZINHA["noite"], peso)
        for p in pessoas:
            if (p, i, "D") in md.x:
                md.custo.append(P_DOBRA * md.x[p, i, "D"])
    altas = [p for p in pessoas if p.prioridade_dobra]
    normais = [p for p in pessoas if p.pode_dobrar and not p.prioridade_dobra]
    ga = md.equilibrar_dobras(altas)
    gn = md.equilibrar_dobras(normais)
    for mes in (12, 1):  # prioridade alta recebe ligeiramente mais
        dif = md.m.NewIntVar(0, 40, "")
        md.m.Add(dif >= gn[mes][0] - ga[mes][1])
        md.custo.append(P_EQUILIBRIO_DOBRAS * dif)
    return md.resolver(180)


def pia(pessoas):
    md = Modelo("Pia", pessoas)
    md.pares_sem_folga_juntos()
    ilma, claudia, daniel = pessoas
    for i in range(N):
        if not dia_aberto(i):
            continue
        fi, fc, fd = md.folga(ilma, i), md.folga(claudia, i), md.folga(daniel, i)
        if domingo(i):
            md.falta(3 - fi - fc - fd, 2, P_COB_SEMANA)
            continue
        md.m.Add(md.v(daniel, i, "CM") <= fi)
        md.m.Add(md.v(daniel, i, "CN") <= fc)
        md.m.Add(md.v(daniel, i, "CM") >= fi - fd)
        md.m.Add(md.v(daniel, i, "CN") >= fc - fd)
        md.m.Add(md.v(daniel, i, "N") + fi <= 1)
        md.m.Add(md.v(daniel, i, "N") + fc <= 1)
        for f in (fi, fc):  # Daniel não deve folgar junto com quem ele cobre
            if not isinstance(f, int) and not isinstance(fd, int):
                md.custo.append(P_COBERTURA_PIA * md.e(f, fd))
    return md.resolver(60)


def refeitorio(pessoas, rafael_cozinha):
    md = Modelo("Refeitório", pessoas)
    (joelma,) = pessoas
    for i in range(N):
        if dia_aberto(i) and rafael_cozinha[i] == "F":
            md.m.Add(md.folga(joelma, i) == 0)
    return md.resolver(30)


def montar_escala():
    from modelo import BAR, COZINHA, PIA, REFEITORIO, SALAO, SUSHI
    escala, info = {}, {}
    escala["Bar"], *info["Bar"] = dupla("Bar", BAR)
    escala["Sushi"], *info["Sushi"] = dupla("Sushi", SUSHI)
    escala["Salão"], *info["Salão"] = salao(SALAO)
    escala["Cozinha"], *info["Cozinha"] = cozinha(COZINHA)
    escala["Pia"], *info["Pia"] = pia(PIA)
    rafael = next(p for p in COZINHA if p.nome == "Rafael")
    escala["Refeitório"], *info["Refeitório"] = refeitorio(REFEITORIO, escala["Cozinha"][rafael])
    return escala, info
