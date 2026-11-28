"""Gera a planilha Excel (15 abas) com fórmulas, cores automáticas e conferências."""

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from modelo import (
    COLETIVA, DATA_ATUALIZACAO, DATAS_ESPECIAIS, DECISOES, DIAS, DOMINGO_COLETIVO, FECHADO,
    HORARIOS, LIMITE_SEMANAL_HORAS, META_COZINHA, META_SALAO, PARES_SEM_FOLGA_JUNTOS,
    RESTAURANTE, SEMANAS, SIGLA_DIA, SIGLAS, mes_do_dia,
)
from otimizador import forcada

COR = {
    "cinza": "D9D9D9", "F": "FF7C80", "FE": "92D050", "D": "F4B183", "DOM": "F8CBE0",
    "C": "BDD7EE", "branco": "FFFFFF", "titulo": "1F3A5F", "alerta": "FFFF00",
    "seguidas": "C00000", "aviso": "FFE699", "manha": "FFF2CC", "noite": "DDEBF7",
}
LEGENDA = [
    ("Datas e dias da semana", "cinza", "—"),
    ("Folga", "F", "F"),
    ("Feriado / restaurante fechado", "FE", "FE"),
    ("Dobra", "D", "D"),
    ("Domingo (horário especial)", "DOM", "DOM"),
    ("Trabalho normal", "branco", "M · N · S"),
    ("Cobertura de turno (Pia)", "C", "CM · CN"),
    ("Mais de 5 dias seguidos ou descanso < 11h", "alerta", "—"),
    ("Folgas seguidas (fora das fixas)", "seguidas", "—"),
]
MESES = {
    12: ("DEZEMBRO / 2026", "Dezembro", [i for i in range(len(DIAS)) if mes_do_dia(i) == 12]),
    1: ("JANEIRO / 2027", "Janeiro", [i for i in range(len(DIAS)) if mes_do_dia(i) == 1]),
}
R_GRUPO, R_NOME, R_HOR, R0 = 4, 5, 6, 7
C0 = 3  # primeira coluna de colaborador (C)
C_AUX = 60  # colunas auxiliares ocultas
ABA_REGRAS = "01 Regras e horários"

fino = Side(style="thin", color="A6A6A6")
BORDA = Border(left=fino, right=fino, top=fino, bottom=fino)
CENTRO = Alignment(horizontal="center", vertical="center", wrap_text=True)


def fill(cor):
    c = COR.get(cor, cor)
    return PatternFill("solid", start_color=c, end_color=c)


def nome_aba(setor, mes):
    ordem = ["Bar", "Sushi", "Salão", "Cozinha", "Pia", "Refeitório", "Resumo"]
    n = ordem.index(setor) + (2 if mes == 12 else 9)
    rotulo = "Resumo geral" if setor == "Resumo" else setor
    return f"{n:02d} {rotulo} – {MESES[mes][1]}"


def q(aba):
    return f"'{aba}'"


def celula(ws, r, c, v=None, negrito=False, cor=None, tam=10, alin=CENTRO, borda=True, fonte_cor=None):
    cel = ws.cell(row=r, column=c, value=v)
    cel.font = Font(bold=negrito, size=tam, color=fonte_cor)
    cel.alignment = alin
    if cor:
        cel.fill = fill(cor)
    if borda:
        cel.border = BORDA
    return cel


# ---------------------------------------------------------------------------
# Posições (calculadas antes de escrever, para as referências entre abas)
# ---------------------------------------------------------------------------
class Layout:
    def __init__(self, setor, mes, pessoas):
        self.setor, self.mes, self.pessoas = setor, mes, pessoas
        self.aba = nome_aba(setor, mes)
        self.dias = MESES[mes][2]
        self.linha = {i: R0 + k for k, i in enumerate(self.dias)}
        self.r_fim = R0 + len(self.dias) - 1
        self.col = {p.chave: C0 + k for k, p in enumerate(pessoas)}
        self.aux = {p.chave: C_AUX + k for k, p in enumerate(pessoas)}
        self.c_aux_conf = C_AUX + len(pessoas)
        self.c_ind = C0 + len(pessoas) + 1
        self.r_tot = self.r_fim + 2

    def faixa(self, p, absoluto=False):
        c = L(self.col[p.chave])
        if absoluto:
            return f"${c}${R0}:${c}${self.r_fim}"
        return f"{c}{R0}:{c}{self.r_fim}"

    def ref(self, p, i, externa=False):
        a = f"{L(self.col[p.chave])}{self.linha[i]}"
        return f"{q(self.aba)}!{a}" if externa else a


def contar_horas(faixas):
    """Soma das horas de uma ou mais faixas, pela tabela de horários da aba 01."""
    partes = []
    for fx in faixas:
        for h in HORARIOS:
            partes.append(f'COUNTIF({fx},"{h.sigla}")*H_{h.sigla}')
    return "+".join(partes)


# ---------------------------------------------------------------------------
# Aba 01
# ---------------------------------------------------------------------------
def aba_regras(wb, ocorrencias, setores):
    ws = wb.active
    ws.title = ABA_REGRAS
    ws["A1"] = f"{RESTAURANTE} · Escala 5x2 · Dezembro/2026 e Janeiro/2027"
    ws["A1"].font = Font(bold=True, size=16, color=COR["titulo"])
    ws["A2"] = (f"Atualizada em {DATA_ATUALIZACAO:%d/%m/%Y}. Semana de segunda a domingo. "
                "Altere as horas ou as metas abaixo e todas as abas recalculam.")
    ws["A2"].font = Font(italic=True, size=9, color="595959")
    for c, w in zip("ABCDEFGH", (34, 22, 12, 12, 16, 14, 60, 14)):
        ws.column_dimensions[c].width = w

    r = 4
    celula(ws, r, 1, "HORÁRIOS PADRONIZADOS", True, borda=False, alin=Alignment(horizontal="left"))
    r += 1
    for c, t in enumerate(["Sigla", "Turno", "Início", "Fim", "Intervalo", "Horas trab."], 1):
        celula(ws, r, c, t, True, "cinza")
    for h in HORARIOS:
        r += 1
        for c, v in enumerate([h.sigla, h.nome, h.inicio, h.fim, h.intervalo, h.horas], 1):
            celula(ws, r, c, v)
        ws.cell(row=r, column=6).number_format = "0.00"
        wb.defined_names[f"H_{h.sigla}"] = DefinedName(f"H_{h.sigla}", attr_text=f"{q(ABA_REGRAS)}!$F${r}")
    for sig, nome in (("F", "Folga"), ("FE", "Restaurante fechado")):
        r += 1
        for c, v in enumerate([sig, nome, "—", "—", "—", 0], 1):
            celula(ws, r, c, v)
    ws.cell(row=r + 1, column=1, value="Horas trab. em decimal (8,40 = 8h24; 9,25 = 9h15).").font = Font(italic=True, size=8)

    r += 3
    celula(ws, r, 1, "METAS E LIMITES (editáveis)", True, borda=False, alin=Alignment(horizontal="left"))
    metas = [("Salão: mínimo por período", META_SALAO, "META_SALAO"),
             ("Cozinha: meta da manhã", META_COZINHA["manha"], "META_MANHA"),
             ("Cozinha: meta da noite", META_COZINHA["noite"], "META_NOITE"),
             ("Limite de horas por semana", LIMITE_SEMANAL_HORAS, "LIMITE_HORAS"),
             ("Máximo de dias seguidos", 5, "MAX_SEGUIDOS")]
    for txt, v, nome in metas:
        r += 1
        celula(ws, r, 1, txt, alin=Alignment(horizontal="left"))
        celula(ws, r, 2, v, True)
        wb.defined_names[nome] = DefinedName(nome, attr_text=f"{q(ABA_REGRAS)}!$B${r}")

    r += 2
    celula(ws, r, 1, "LEGENDA DE CORES", True, borda=False, alin=Alignment(horizontal="left"))
    r += 1
    for c, t in enumerate(["Identificação", "Cor", "Sigla"], 1):
        celula(ws, r, c, t, True, "cinza")
    for txt, cor, sig in LEGENDA:
        r += 1
        celula(ws, r, 1, txt, alin=Alignment(horizontal="left"))
        celula(ws, r, 2, "", cor=cor)
        celula(ws, r, 3, sig)

    r += 2
    celula(ws, r, 1, "DATAS ESPECIAIS", True, borda=False, alin=Alignment(horizontal="left"))
    for dt_, txt in DATAS_ESPECIAIS:
        r += 1
        celula(ws, r, 1, f"{dt_:%d/%m/%Y} ({SIGLA_DIA[dt_.weekday()]})", alin=Alignment(horizontal="left"))
        cel = celula(ws, r, 2, txt, alin=Alignment(horizontal="left", wrap_text=False), borda=False)

    r += 2
    celula(ws, r, 1, "DECISÕES ADOTADAS PARA OS PONTOS EM ABERTO", True, borda=False, alin=Alignment(horizontal="left"))
    for tema, txt in DECISOES:
        r += 1
        celula(ws, r, 1, tema, True, alin=Alignment(horizontal="left", vertical="top"))
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=7)
        celula(ws, r, 2, txt, alin=Alignment(horizontal="left", vertical="top", wrap_text=True))
        ws.row_dimensions[r].height = 15 * max(1, len(txt) // 110 + 1)

    r += 2
    celula(ws, r, 1, "EQUIPE E RESTRIÇÕES", True, borda=False, alin=Alignment(horizontal="left"))
    r += 1
    for c, t in enumerate(["Colaborador", "Setor", "Turno", "Horário", "Pode dobrar", "Dom. folga/mês"], 1):
        celula(ws, r, c, t, True, "cinza")
    celula(ws, r, 7, "Restrições", True, "cinza")
    hor = {h.sigla: h for h in HORARIOS}
    for setor, pessoas in setores:
        for p in pessoas:
            r += 1
            h = hor[p.sigla]
            pode = "Sim" if setor in ("Bar", "Sushi") or p.pode_dobrar else "Não"
            dom = "Todos (não trabalha)" if 6 in p.nao_trabalha else ("2" if p.mulher else "1")
            for c, v in enumerate([p.nome, setor, h.nome, f"{h.inicio}–{h.fim}", pode, dom, p.observacao], 1):
                celula(ws, r, c, v, alin=Alignment(horizontal="left"))

    r += 2
    celula(ws, r, 1, "SITUAÇÕES IDENTIFICADAS NA MONTAGEM", True, borda=False, alin=Alignment(horizontal="left"))
    ws.cell(row=r + 1, column=1, value=("Lista fixa gerada na montagem. As colunas 'Conferência' e a linha "
                                        "'Pendências' de cada aba se atualizam sozinhas após qualquer alteração.")).font = Font(italic=True, size=8)
    r += 2
    for c, t in enumerate(["Tipo", "Setor", "Data", "Colaborador", "Regra"], 1):
        celula(ws, r, c, t, True, "cinza")
    ws.merge_cells(start_row=r, start_column=6, end_row=r, end_column=7)
    celula(ws, r, 6, "Detalhe", True, "cinza")
    cores_tipo = {"Não atendida": "FFC7CE", "Atenção": COR["aviso"], "Exceção prevista": "E2EFDA"}
    for o in ocorrencias:
        r += 1
        for c, v in enumerate([o["tipo"], o["setor"], o["data"], o["pessoa"], o["regra"]], 1):
            celula(ws, r, c, v, cor=cores_tipo[o["tipo"]] if c == 1 else None, tam=9,
                   alin=Alignment(horizontal="left", vertical="top", wrap_text=True))
        ws.merge_cells(start_row=r, start_column=6, end_row=r, end_column=7)
        celula(ws, r, 6, o["detalhe"], tam=9, alin=Alignment(horizontal="left", vertical="top", wrap_text=True))
    ws.freeze_panes = "A4"
    impressao(ws, paisagem=False)


def impressao(ws, paisagem, linhas_titulo=None):
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape" if paisagem else "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5
    ws.print_options.horizontalCentered = True
    if linhas_titulo:
        ws.print_title_rows = linhas_titulo
    ws.oddFooter.center.text = f"{RESTAURANTE} · atualizada em {DATA_ATUALIZACAO:%d/%m/%Y} · página &P de &N"
    ws.oddFooter.center.size = 8


# ---------------------------------------------------------------------------
# Indicadores diários por setor: [(cabeçalho, função(linha) -> fórmula)], partes do alerta
# ---------------------------------------------------------------------------
def indicadores(lay, layouts):
    ps = lay.pessoas
    por = {p.nome: p for p in ps}
    c = lambda nome, r: f"{L(lay.col[por[nome].chave])}{r}"  # noqa: E731
    faixa_linha = lambda grupo, r: f"{L(lay.col[grupo[0].chave])}{r}:{L(lay.col[grupo[-1].chave])}{r}"  # noqa: E731
    trab = lambda fx: f'SUMPRODUCT(({fx}<>"F")*({fx}<>"FE")*({fx}<>""))'  # noqa: E731
    ind, alerta = [], []
    s = lay.setor
    if s in ("Bar", "Sushi"):
        ind = [("Folgas", lambda r: f'=COUNTIF({faixa_linha(ps, r)},"F")'),
               ("Dobras", lambda r: f'=COUNTIF({faixa_linha(ps, r)},"D")')]
        alerta = [lambda r, ci: f'IF({ci[0]}{r}>=2,"ALERTA: folga simultânea; ","")',
                  lambda r, ci: f'IF(AND({ci[0]}{r}=1,$B{r}<>"DOM",{ci[1]}{r}=0),"ALERTA: folga sem dobra do colega; ","")']
    elif s == "Salão":
        jantar = [p for p in ps if p.papel == "salao"]
        ind = [("Almoço", lambda r: f"={trab(faixa_linha(ps, r))}"),
               ("Jantar", lambda r: f"={trab(faixa_linha(jantar, r))}")]
        alerta = [lambda r, ci: f'IF({ci[0]}{r}<META_SALAO,"Almoço abaixo do mínimo; ","")',
                  lambda r, ci: f'IF({ci[1]}{r}<META_SALAO,"Jantar abaixo do mínimo; ","")']
        for a, b in PARES_SEM_FOLGA_JUNTOS["Salão"]:
            alerta.append(lambda r, ci, a=a, b=b:
                          f'IF(AND({c(a, r)}="F",{c(b, r)}="F"),"ALERTA: {a} e {b} de folga; ","")')
    elif s == "Cozinha":
        manha = [p for p in ps if p.papel == "manha"]
        noite = [p for p in ps if p.papel == "noite"]
        ind = [("Colab. manhã", lambda r: f"={trab(faixa_linha(manha, r))}"),
               ("Colab. noite", lambda r: f"={trab(faixa_linha(noite, r))}"),
               ("Dobras manhã", lambda r: f'=COUNTIF({faixa_linha(noite, r)},"D")'),
               ("Dobras noite", lambda r: f'=COUNTIF({faixa_linha(manha, r)},"D")'),
               ("Efetivo manhã", None), ("Efetivo noite", None), ("Déficit", None)]
        alerta = [
            lambda r, ci: f'IF(COUNTIF({faixa_linha(manha, r)},"F")>=3,"3 ou mais da manhã de folga; ","")',
            lambda r, ci: (f'IF(AND({c("Rafael", r)}="F",{c("Miro", r)}="F",{c("Chef", r)}="F"),'
                           f'"ALERTA: Rafael, Miro e Chef de folga; ",IF(({c("Rafael", r)}="F")+({c("Miro", r)}="F")'
                           f'+({c("Chef", r)}="F")=2,"2 do trio Rafael/Miro/Chef de folga; ",""))'),
            lambda r, ci: f'IF(AND({c("Rafael", r)}="F",{c("Felix", r)}="F"),"ALERTA: Rafael e Felix de folga; ","")',
            lambda r, ci: (f'IF(OR({c("Rony", r)}="D",{c("Edna", r)}="D",{c("Moura", r)}="D"),'
                           f'"ALERTA: dobra de quem não dobra; ","")'),
            lambda r, ci: f'IF(AND({c("Rafael", r)}="D",OR($B{r}="TER",$B{r}="QUA")),"ALERTA: Rafael dobra ter/qua; ","")',
            lambda r, ci: f'IF(AND({c("Edna", r)}<>"F",OR($B{r}="SÁB",$B{r}="DOM")),"ALERTA: Edna escalada no fim de semana; ","")',
            lambda r, ci: f'IF(AND({c("Moura", r)}<>"F",OR($B{r}="SEG",$B{r}="TER")),"ALERTA: Moura escalado seg/ter; ","")',
            lambda r, ci: f'IF({ci[6]}{r}>0,"Déficit de "&{ci[6]}{r}&"; ","")',
        ]
    elif s == "Pia":
        il, cl, da = (c(n, 0)[:-1] for n in ("Ilma", "Claudia", "Daniel"))
        ind = [("Manhã", lambda r: f'=OR({il}{r}="M",{il}{r}="DOM")+OR({da}{r}="CM",{da}{r}="DOM")'),
               ("Noite", lambda r: f'=OR({cl}{r}="N",{cl}{r}="DOM")+OR({da}{r}="N",{da}{r}="CN",{da}{r}="D")')]
        alerta = [lambda r, ci: f'IF(AND({il}{r}="F",{cl}{r}="F"),"ALERTA: Ilma e Claudia de folga; ","")',
                  lambda r, ci: f'IF(AND($B{r}<>"DOM",{ci[0]}{r}=0),"ALERTA: manhã descoberta; ","")',
                  lambda r, ci: f'IF(AND($B{r}<>"DOM",{ci[1]}{r}=0),"ALERTA: noite descoberta; ","")',
                  lambda r, ci: f'IF(AND({da}{r}="F",OR({il}{r}="F",{cl}{r}="F")),"Daniel de folga junto; ","")',
                  lambda r, ci: f'IF(AND($B{r}="DOM",{ci[0]}{r}<2),"Domingo com 1 pessoa; ","")']
    elif s == "Refeitório":
        coz = layouts[("Cozinha", lay.mes)]
        rafael = next(p for p in coz.pessoas if p.nome == "Rafael")
        jo = c("Joelma", 0)[:-1]
        ind = [("Rafael (cozinha)", lambda r: f"={q(coz.aba)}!{L(coz.col[rafael.chave])}{r}"),
               ("Cobertura", lambda r: f'=IF({jo}{r}="F","Cobertura a definir","Joelma")')]
        alerta = [lambda r, ci: f'IF(AND({jo}{r}="F",{ci[0]}{r}="F"),"ALERTA: folga junto com Rafael; ","")',
                  lambda r, ci: f'IF(AND({jo}{r}="F",$B{r}="SÁB"),"Folga no sábado; ","")']
    return ind, alerta


# ---------------------------------------------------------------------------
# Abas de setor
# ---------------------------------------------------------------------------
def aba_setor(wb, lay, escala, layouts):
    ws = wb.create_sheet(lay.aba)
    ps, setor, mes = lay.pessoas, lay.setor, lay.mes
    ind, alerta = indicadores(lay, layouts)
    n_ind = len(ind) + 1
    c_fim_ind = lay.c_ind + n_ind - 1
    ultima = c_fim_ind

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ultima)
    celula(ws, 1, 1, f"ESCALA DE TRABALHO – {setor.upper()}", True, tam=14, borda=False,
           fonte_cor=COR["titulo"])
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ultima)
    celula(ws, 2, 1, f"{MESES[mes][0]} · {RESTAURANTE} · escala 5x2 · atualizada em {DATA_ATUALIZACAO:%d/%m/%Y}",
           tam=10, borda=False, fonte_cor="595959")

    # Cabeçalho
    for c, t in ((1, "Data"), (2, "Dia")):
        ws.merge_cells(start_row=R_GRUPO, start_column=c, end_row=R_HOR, end_column=c)
        celula(ws, R_GRUPO, c, t, True, "cinza")
        for r in (R_NOME, R_HOR):
            ws.cell(row=r, column=c).border = BORDA
    grupos = []
    if setor == "Cozinha":
        for papel, rot, cor in (("manha", "MANHÃ", "manha"), ("noite", "NOITE", "noite")):
            g = [p for p in ps if p.papel == papel]
            grupos.append((g, f"COZINHA – {rot}", cor))
    else:
        grupos.append((ps, setor.upper(), "cinza"))
    hor = {h.sigla: h for h in HORARIOS}
    for g, rot, cor in grupos:
        c1, c2 = lay.col[g[0].chave], lay.col[g[-1].chave]
        if c2 > c1:
            ws.merge_cells(start_row=R_GRUPO, start_column=c1, end_row=R_GRUPO, end_column=c2)
        celula(ws, R_GRUPO, c1, rot, True, cor)
        for p in g:
            col = lay.col[p.chave]
            ws.cell(row=R_GRUPO, column=col).border = BORDA
            celula(ws, R_NOME, col, p.nome, True, cor)
            h = hor[p.sigla]
            celula(ws, R_HOR, col, f"{h.sigla} {h.inicio}–{h.fim}", tam=8, cor=cor)
            ws.column_dimensions[L(col)].width = 11
    ws.merge_cells(start_row=R_GRUPO, start_column=lay.c_ind, end_row=R_GRUPO, end_column=c_fim_ind)
    celula(ws, R_GRUPO, lay.c_ind, "CONTROLE DIÁRIO (automático)", True, "cinza")
    cols_ind = []
    for k, (t, _) in enumerate(ind + [("Conferência", None)]):
        col = lay.c_ind + k
        cols_ind.append(L(col))
        ws.merge_cells(start_row=R_NOME, start_column=col, end_row=R_HOR, end_column=col)
        celula(ws, R_NOME, col, t, True, "cinza", tam=9)
        ws.cell(row=R_HOR, column=col).border = BORDA
        ws.cell(row=R_GRUPO, column=col).border = BORDA
        ws.column_dimensions[L(col)].width = 10
    ws.column_dimensions[cols_ind[-1]].width = 42
    ws.column_dimensions["A"].width = 7
    ws.column_dimensions["B"].width = 6
    ws.column_dimensions[L(lay.c_ind - 1)].width = 2
    ws.row_dimensions[R_HOR].height = 24

    # Dias
    for i in lay.dias:
        r = lay.linha[i]
        cor = "cinza"
        if DIAS[i].weekday() == 6:
            cor = "DOM"
        if i in FECHADO:
            cor = "FE"
        elif i in COLETIVA and DIAS[i].weekday() != 6:
            cor = "F"
        cd = celula(ws, r, 1, DIAS[i], True, cor, tam=9)
        cd.number_format = "dd/mm"
        celula(ws, r, 2, SIGLA_DIA[DIAS[i].weekday()], True, cor, tam=9)
        for p in ps:
            celula(ws, r, lay.col[p.chave], escala[setor][p][i], tam=10)
        if i in FECHADO or i in COLETIVA:
            texto = "Fechado" if i in FECHADO else "Folga coletiva"
            for k in range(n_ind):
                celula(ws, r, lay.c_ind + k, texto if k == n_ind - 1 else "—", tam=9, cor=cor)
            continue
        for k, (t, f) in enumerate(ind):
            col = lay.c_ind + k
            if f is None:  # efetivos e déficit da cozinha
                ci = cols_ind
                f = {"Efetivo manhã": lambda r: f"={ci[0]}{r}+{ci[2]}{r}",
                     "Efetivo noite": lambda r: f"={ci[1]}{r}+{ci[3]}{r}",
                     "Déficit": lambda r: f"=MAX(0,META_MANHA-{ci[4]}{r})+MAX(0,META_NOITE-{ci[5]}{r})"}[t]
            celula(ws, r, col, f(r), tam=9, negrito=t in ("Déficit", "Efetivo manhã", "Efetivo noite"))
        aux = L(lay.c_aux_conf)
        ws.cell(row=r, column=lay.c_aux_conf, value="=" + "&".join(a(r, cols_ind) for a in alerta))
        celula(ws, r, c_fim_ind, f'=IF({aux}{r}="","OK",{aux}{r})', tam=8,
               alin=Alignment(horizontal="left", vertical="center", wrap_text=True))

    # Auxiliares: dias seguidos de trabalho (colunas ocultas)
    for p in ps:
        ca, cp = L(lay.aux[p.chave]), L(lay.col[p.chave])
        ws.cell(row=R_NOME, column=lay.aux[p.chave], value=f"seguidos {p.nome}")
        for i in lay.dias:
            r = lay.linha[i]
            if r == R0:
                if mes == 1:
                    dez = layouts[(setor, 12)]
                    ant = f"{q(dez.aba)}!{L(dez.aux[p.chave])}{dez.r_fim}"
                else:
                    ant = "0"
            else:
                ant = f"{ca}{r - 1}"
            ws.cell(row=r, column=lay.aux[p.chave],
                    value=f'=IF(OR({cp}{r}="F",{cp}{r}="FE",{cp}{r}=""),0,{ant}+1)')
    for col in range(C_AUX, lay.c_aux_conf + 1):
        ws.column_dimensions[L(col)].hidden = True

    # Validação (lista suspensa)
    dv = DataValidation(type="list", formula1='"' + ",".join(SIGLAS) + '"', allow_blank=True,
                        showErrorMessage=True, errorTitle="Sigla inválida",
                        error="Use: " + ", ".join(SIGLAS))
    ws.add_data_validation(dv)
    for p in ps:
        dv.add(lay.faixa(p))

    # Formatação condicional nas células da escala
    for p in ps:
        fx = lay.faixa(p)
        cp, ca = L(lay.col[p.chave]), L(lay.aux[p.chave])
        ws.conditional_formatting.add(fx, FormulaRule(formula=[f"{ca}{R0}>MAX_SEGUIDOS"], stopIfTrue=True,
                                                      fill=fill("alerta"), font=Font(bold=True, color="C00000")))
        fx2 = f"{cp}{R0 + 1}:{cp}{lay.r_fim}"
        ws.conditional_formatting.add(fx2, FormulaRule(
            formula=[f'AND(OR({cp}{R0 + 1}="M",{cp}{R0 + 1}="CM"),OR({cp}{R0}="N",{cp}{R0}="CN",{cp}{R0}="S",{cp}{R0}="D"))'],
            stopIfTrue=True, fill=fill("alerta"), font=Font(bold=True, color="C00000")))
        if not p.nao_trabalha:
            ws.conditional_formatting.add(fx2, FormulaRule(
                formula=[f'AND({cp}{R0 + 1}="F",{cp}{R0}="F",$A{R0 + 1}<>DATE(2027,1,3))'],
                stopIfTrue=True, fill=fill("seguidas"), font=Font(bold=True, color="FFFFFF")))
    todas = f"{L(C0)}{R0}:{L(C0 + len(ps) - 1)}{lay.r_fim}"
    for sig, cor in (("F", "F"), ("FE", "FE"), ("D", "D"), ("DOM", "DOM"), ("CM", "C"), ("CN", "C")):
        ws.conditional_formatting.add(todas, CellIsRule(operator="equal", formula=[f'"{sig}"'],
                                                        fill=fill(cor), font=Font(bold=sig in ("F", "D"))))
    conf = f"{cols_ind[-1]}{R0}:{cols_ind[-1]}{lay.r_fim}"
    ws.conditional_formatting.add(conf, FormulaRule(formula=[f'ISNUMBER(SEARCH("ALERTA",{cols_ind[-1]}{R0}))'],
                                                    stopIfTrue=True, fill=fill("FFC7CE"), font=Font(bold=True, color="9C0006")))
    ws.conditional_formatting.add(conf, FormulaRule(
        formula=[f'AND({cols_ind[-1]}{R0}<>"OK",{cols_ind[-1]}{R0}<>"Fechado",{cols_ind[-1]}{R0}<>"Folga coletiva")'],
        fill=fill("aviso")))
    if setor == "Salão":
        for k in (0, 1):
            fx = f"{cols_ind[k]}{R0}:{cols_ind[k]}{lay.r_fim}"
            ws.conditional_formatting.add(fx, CellIsRule(operator="lessThan", formula=["META_SALAO"],
                                                         fill=fill("FFC7CE"), font=Font(bold=True, color="9C0006")))
    if setor == "Cozinha":
        for k, meta in ((4, "META_MANHA"), (5, "META_NOITE")):
            fx = f"{cols_ind[k]}{R0}:{cols_ind[k]}{lay.r_fim}"
            ws.conditional_formatting.add(fx, CellIsRule(operator="lessThan", formula=[meta],
                                                         fill=fill("FFC7CE"), font=Font(bold=True, color="9C0006")))
        fx = f"{cols_ind[6]}{R0}:{cols_ind[6]}{lay.r_fim}"
        ws.conditional_formatting.add(fx, CellIsRule(operator="greaterThan", formula=["0"],
                                                     fill=fill("FFC7CE"), font=Font(bold=True, color="9C0006")))
    if setor == "Pia":
        for k in (0, 1):
            fx = f"{cols_ind[k]}{R0}:{cols_ind[k]}{lay.r_fim}"
            ws.conditional_formatting.add(fx, CellIsRule(operator="equal", formula=["0"], fill=fill("FFC7CE")))

    totais_individuais(ws, lay, layouts)
    ws.freeze_panes = ws.cell(row=R0, column=C0)
    impressao(ws, paisagem=len(ps) + n_ind > 9, linhas_titulo=f"{R_GRUPO}:{R_HOR}")
    return ws


def semanas_do_mes(mes):
    return [s for s in SEMANAS if any(mes_do_dia(i) == mes for i in s)]


def faixas_semana(lay, layouts, p, semana):
    """Faixas (desta aba e da aba do outro mês) que cobrem os dias da semana."""
    faixas = []
    for mes in (12, 1):
        dias = [i for i in semana if mes_do_dia(i) == mes]
        if not dias:
            continue
        ly = layouts[(lay.setor, mes)]
        c = L(ly.col[p.chave])
        fx = f"{c}{ly.linha[dias[0]]}:{c}{ly.linha[dias[-1]]}"
        faixas.append(fx if ly is lay else f"{q(ly.aba)}!{fx}")
    return faixas


def totais_individuais(ws, lay, layouts):
    rotulos = ["Folgas mensais", "Dobras mensais", "Domingos de folga", "Domingos previstos",
               "Dias trabalhados", "Dias de feriado fechado", "Horas trabalhadas",
               "Máx. dias consecutivos", "Folgas seguidas", "Pendências e irregularidades"]
    r0 = lay.r_tot
    linhas = {t: r0 + k for k, t in enumerate(rotulos)}
    r_aux_pend = r0 + len(rotulos)
    semanas = semanas_do_mes(lay.mes)
    r_sem = r_aux_pend + 2
    for t, r in linhas.items():
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        celula(ws, r, 1, t, True, "cinza", tam=8, alin=Alignment(horizontal="left", vertical="center", wrap_text=True))
        ws.cell(row=r, column=2).border = BORDA
    ws.row_dimensions[linhas["Pendências e irregularidades"]].height = 60
    ws.row_dimensions[r_aux_pend].hidden = True

    ws.merge_cells(start_row=r_sem, start_column=1, end_row=r_sem, end_column=2 + len(lay.pessoas))
    celula(ws, r_sem, 1, "CONTROLE SEMANAL (segunda a domingo) – folgas e horas por semana", True, "cinza", tam=9)
    r_folga = {tuple(s): r_sem + 1 + k for k, s in enumerate(semanas)}
    r_horas = {tuple(s): r_sem + 1 + len(semanas) + k for k, s in enumerate(semanas)}
    for s in semanas:
        per = f"{DIAS[s[0]]:%d/%m}–{DIAS[s[-1]]:%d/%m}"
        for rr, tipo in ((r_folga[tuple(s)], "Folgas"), (r_horas[tuple(s)], "Horas")):
            ws.merge_cells(start_row=rr, start_column=1, end_row=rr, end_column=2)
            celula(ws, rr, 1, f"{tipo} {per}", tam=8, cor="cinza", alin=Alignment(horizontal="left"))
            ws.cell(row=rr, column=2).border = BORDA

    dias_col = f"$B${R0}:$B${lay.r_fim}"
    for p in lay.pessoas:
        col = lay.col[p.chave]
        cl = L(col)
        fx = lay.faixa(p)
        ref = lambda t: f"{cl}{linhas[t]}"  # noqa: E731
        v = {
            "Folgas mensais": f'=COUNTIF({fx},"F")',
            "Dobras mensais": f'=COUNTIF({fx},"D")',
            "Domingos de folga": f'=SUMPRODUCT(({dias_col}="DOM")*({fx}="F"))',
            "Domingos previstos": p.domingos_previstos(lay.mes),
            "Dias trabalhados": f'=SUMPRODUCT(({fx}<>"F")*({fx}<>"FE")*({fx}<>""))',
            "Dias de feriado fechado": f'=COUNTIF({fx},"FE")',
            "Horas trabalhadas": f"={contar_horas([fx])}",
            "Máx. dias consecutivos": f"=MAX({L(lay.aux[p.chave])}{R0}:{L(lay.aux[p.chave])}{lay.r_fim})",
        }
        pares_fixos = sum(1 for i in lay.dias[1:] if forcada(p, i) and forcada(p, i - 1) and i - 1 in lay.linha)
        a, b = f"{cl}{R0 + 1}:{cl}{lay.r_fim}", f"{cl}{R0}:{cl}{lay.r_fim - 1}"
        v["Folgas seguidas"] = f'=SUMPRODUCT(({a}="F")*({b}="F"))-{pares_fixos}'
        for t, val in v.items():
            cel = celula(ws, linhas[t], col, val, tam=9, negrito=t in ("Folgas mensais", "Dobras mensais"))
            if t == "Horas trabalhadas":
                cel.number_format = "0.00"
        for s in semanas:
            fxs = faixas_semana(lay, layouts, p, s)
            celula(ws, r_folga[tuple(s)], col, "=" + "+".join(f'COUNTIF({f},"F")' for f in fxs), tam=9)
            celula(ws, r_horas[tuple(s)], col, f"={contar_horas(fxs)}", tam=9).number_format = "0.0"
        cf = [f"{cl}{r_folga[tuple(s)]}" for s in semanas]
        ch = [f"{cl}{r_horas[tuple(s)]}" for s in semanas]
        interj = (f'SUMPRODUCT((({a}="M")+({a}="CM"))*(({b}="N")+({b}="CN")+({b}="S")+({b}="D")))')
        partes = [
            f'IF({ref("Máx. dias consecutivos")}>MAX_SEGUIDOS,"Mais de 5 dias seguidos; ","")',
            f'IF({interj}>0,"Descanso menor que 11h; ","")',
            f'IF({ref("Folgas seguidas")}>0,"Folgas seguidas; ","")',
            f'IF({ref("Domingos de folga")}<>{ref("Domingos previstos")},"Domingos: "&{ref("Domingos de folga")}&" de "&{ref("Domingos previstos")}&"; ","")',
            f'IF(MIN({",".join(cf)})<2,"Semana com menos de 2 folgas; ","")',
            f'IF(MAX({",".join(ch)})>LIMITE_HORAS,"Semana acima do limite de horas; ","")',
        ]
        if lay.setor == "Cozinha" and not p.pode_dobrar:
            partes.append(f'IF({ref("Dobras mensais")}>0,"Dobra não permitida; ","")')
        if p.sem_dobra_semana:
            dias_sem = "+".join(f'({dias_col}="{SIGLA_DIA[k]}")' for k in sorted(p.sem_dobra_semana))
            partes.append(f'IF(SUMPRODUCT(({fx}="D")*({dias_sem}))>0,"Dobra em dia proibido; ","")')
        if p.nao_trabalha:
            dias_nt = "+".join(f'({dias_col}="{SIGLA_DIA[k]}")' for k in sorted(p.nao_trabalha))
            partes.append(f'IF(SUMPRODUCT(({fx}<>"F")*({fx}<>"FE")*({dias_nt}))>0,"Escalado em dia sem trabalho; ","")')
        for i in p.domingos_fixos + p.folgas_obrigatorias:
            if i in lay.linha:
                partes.append(f'IF({cl}{lay.linha[i]}<>"F","Folga fixa {DIAS[i]:%d/%m} não respeitada; ","")')
        if p.segundas_folga_mes:
            seg = [i for i in lay.dias if DIAS[i].weekday() == 0 and DIAS[i].month == (12 if lay.mes == 12 else 1)]
            r1, r2 = lay.linha[seg[0]], lay.r_fim
            partes.append(f'IF(SUMPRODUCT(($B${r1}:$B${r2}="SEG")*({cl}{r1}:{cl}{r2}="F"))'
                          f'<>{p.segundas_folga_mes},"Segundas de folga diferente de {p.segundas_folga_mes}; ","")')
        ws.cell(row=r_aux_pend, column=col, value="=" + "&".join(partes))
        celula(ws, linhas["Pendências e irregularidades"], col,
               f'=IF({cl}{r_aux_pend}="","OK",{cl}{r_aux_pend})', tam=7,
               alin=Alignment(horizontal="center", vertical="top", wrap_text=True))
    # Cores dos totais semanais e das pendências
    c1, c2 = L(C0), L(C0 + len(lay.pessoas) - 1)
    rf1, rf2 = min(r_folga.values()), max(r_folga.values())
    rh1, rh2 = min(r_horas.values()), max(r_horas.values())
    ws.conditional_formatting.add(f"{c1}{rf1}:{c2}{rf2}", CellIsRule(operator="lessThan", formula=["2"], fill=fill("FFC7CE")))
    ws.conditional_formatting.add(f"{c1}{rf1}:{c2}{rf2}", CellIsRule(operator="greaterThan", formula=["2"], fill=fill("aviso")))
    ws.conditional_formatting.add(f"{c1}{rh1}:{c2}{rh2}", CellIsRule(operator="greaterThan", formula=["LIMITE_HORAS"], fill=fill("FFC7CE")))
    rp = linhas["Pendências e irregularidades"]
    ws.conditional_formatting.add(f"{c1}{rp}:{c2}{rp}", CellIsRule(operator="notEqual", formula=['"OK"'], fill=fill("aviso")))
    rm = linhas["Máx. dias consecutivos"]
    ws.conditional_formatting.add(f"{c1}{rm}:{c2}{rm}", CellIsRule(operator="greaterThan", formula=["MAX_SEGUIDOS"], fill=fill("FFC7CE")))
    rd = linhas["Domingos de folga"]
    ws.conditional_formatting.add(f"{c1}{rd}:{c2}{rd}", FormulaRule(formula=[f"{c1}{rd}<>{c1}{rd + 1}"], fill=fill("aviso")))
    lay.linhas_totais = linhas
    if True:  # legenda dos horários
        r_leg = max(r_horas.values()) + 2
        ws.merge_cells(start_row=r_leg, start_column=1, end_row=r_leg, end_column=2 + len(lay.pessoas) + 3)
        hor = " · ".join(f"{h.sigla} {h.inicio}–{h.fim}" for h in HORARIOS)
        celula(ws, r_leg, 1, f"{hor} · F folga · FE restaurante fechado", tam=8, borda=False,
               alin=Alignment(horizontal="left", wrap_text=True))
        ws.row_dimensions[r_leg].height = 24


# ---------------------------------------------------------------------------
# Resumo geral
# ---------------------------------------------------------------------------
def aba_resumo(wb, mes, setores, layouts):
    ws = wb.create_sheet(nome_aba("Resumo", mes))
    ws["A1"] = f"RESUMO GERAL – {MESES[mes][0]}"
    ws["A1"].font = Font(bold=True, size=14, color=COR["titulo"])
    ws["A2"] = f"{RESTAURANTE} · tudo vem das abas de cada setor por fórmula · atualizada em {DATA_ATUALIZACAO:%d/%m/%Y}"
    ws["A2"].font = Font(italic=True, size=9, color="595959")
    cab = ["Setor", "Colaborador", "Turno", "Folgas", "Dobras", "Domingos de folga", "Domingos previstos",
           "Dias trabalhados", "Feriado fechado", "Horas trabalhadas", "Máx. dias seguidos", "Pendências"]
    r = 4
    for c, t in enumerate(cab, 1):
        celula(ws, r, c, t, True, "cinza", tam=9)
    mapa = [("Folgas mensais", 4), ("Dobras mensais", 5), ("Domingos de folga", 6), ("Domingos previstos", 7),
            ("Dias trabalhados", 8), ("Dias de feriado fechado", 9), ("Horas trabalhadas", 10),
            ("Máx. dias consecutivos", 11), ("Pendências e irregularidades", 12)]
    hor = {h.sigla: h.nome for h in HORARIOS}
    r_ini = r + 1
    for setor, pessoas in setores:
        lay = layouts[(setor, mes)]
        for p in pessoas:
            r += 1
            celula(ws, r, 1, setor, tam=9)
            celula(ws, r, 2, p.nome, True, tam=9)
            celula(ws, r, 3, hor[p.sigla], tam=9)
            for rot, c in mapa:
                cel = celula(ws, r, c, f"={q(lay.aba)}!{L(lay.col[p.chave])}{lay.linhas_totais[rot]}", tam=9,
                             alin=Alignment(horizontal="left" if c == 12 else "center", vertical="center", wrap_text=True))
                if c == 10:
                    cel.number_format = "0.00"
    r += 1
    celula(ws, r, 1, "TOTAL", True, "cinza", tam=9)
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
    for c in (4, 5, 6, 8, 9, 10):
        celula(ws, r, c, f"=SUM({L(c)}{r_ini}:{L(c)}{r - 1})", True, "cinza", tam=9)
    ws.conditional_formatting.add(f"L{r_ini}:L{r - 1}", CellIsRule(operator="notEqual", formula=['"OK"'], fill=fill("aviso")))
    ws.conditional_formatting.add(f"F{r_ini}:F{r - 1}", FormulaRule(formula=[f"F{r_ini}<>G{r_ini}"], fill=fill("aviso")))
    for c, w in zip(range(1, 13), (11, 13, 10, 8, 8, 10, 10, 10, 9, 10, 10, 48)):
        ws.column_dimensions[L(c)].width = w

    # Visão diária da operação
    r += 3
    celula(ws, r, 1, "COBERTURA DIÁRIA DA OPERAÇÃO", True, borda=False, alin=Alignment(horizontal="left"))
    r += 1
    cab2 = ["Data", "Dia", "Bar", "Sushi", "Salão almoço", "Salão jantar", "Coz. efetivo manhã",
            "Coz. efetivo noite", "Coz. déficit", "Pia manhã", "Pia noite", "Refeitório"]
    for c, t in enumerate(cab2, 1):
        celula(ws, r, c, t, True, "cinza", tam=9)
    fontes = [("Bar", -1), ("Sushi", -1), ("Salão", 0), ("Salão", 1), ("Cozinha", 4), ("Cozinha", 5),
              ("Cozinha", 6), ("Pia", 0), ("Pia", 1), ("Refeitório", 1)]
    r1 = r + 1
    dias = MESES[mes][2]
    for i in dias:
        r += 1
        cor = "DOM" if DIAS[i].weekday() == 6 else ("FE" if i in FECHADO else ("F" if i in COLETIVA else "cinza"))
        celula(ws, r, 1, DIAS[i], True, cor, tam=9).number_format = "dd/mm"
        celula(ws, r, 2, SIGLA_DIA[DIAS[i].weekday()], True, cor, tam=9)
        for k, (setor, idx) in enumerate(fontes):
            lay = layouts[(setor, mes)]
            n_ind = len(indicadores(lay, layouts)[0]) + 1
            col = lay.c_ind + (n_ind - 1 if idx == -1 else idx)
            celula(ws, r, 3 + k, f"={q(lay.aba)}!{L(col)}{lay.linha[i]}", tam=8,
                   alin=Alignment(horizontal="center", vertical="center", wrap_text=True))
    for c in ("C", "D"):
        ws.conditional_formatting.add(f"{c}{r1}:{c}{r}", FormulaRule(formula=[f'ISNUMBER(SEARCH("ALERTA",{c}{r1}))'], fill=fill("FFC7CE")))
    for c in ("E", "F"):
        ws.conditional_formatting.add(f"{c}{r1}:{c}{r}", FormulaRule(formula=[f'AND(ISNUMBER({c}{r1}),{c}{r1}<META_SALAO)'], fill=fill("FFC7CE")))
    ws.conditional_formatting.add(f"G{r1}:G{r}", FormulaRule(formula=[f"AND(ISNUMBER(G{r1}),G{r1}<META_MANHA)"], fill=fill("FFC7CE")))
    ws.conditional_formatting.add(f"H{r1}:H{r}", FormulaRule(formula=[f"AND(ISNUMBER(H{r1}),H{r1}<META_NOITE)"], fill=fill("FFC7CE")))
    ws.conditional_formatting.add(f"I{r1}:I{r}", FormulaRule(formula=[f"AND(ISNUMBER(I{r1}),I{r1}>0)"], fill=fill("FFC7CE")))
    for c in ("J", "K"):
        ws.conditional_formatting.add(f"{c}{r1}:{c}{r}", FormulaRule(formula=[f"AND(ISNUMBER({c}{r1}),{c}{r1}=0)"], fill=fill("FFC7CE")))
    ws.conditional_formatting.add(f"L{r1}:L{r}", CellIsRule(operator="equal", formula=['"Cobertura a definir"'], fill=fill("aviso")))
    ws.freeze_panes = "A5"
    impressao(ws, paisagem=True)


def gerar_excel(caminho, escala, setores, ocorrencias):
    wb = Workbook()
    aba_regras(wb, ocorrencias, setores)
    layouts = {(s, m): Layout(s, m, ps) for s, ps in setores for m in (12, 1)}
    for mes in (12, 1):
        for setor, _ in setores:
            aba_setor(wb, layouts[(setor, mes)], escala, layouts)
        aba_resumo(wb, mes, setores, layouts)
    wb.calculation.fullCalcOnLoad = True
    wb.save(caminho)
    return len(wb.sheetnames)
