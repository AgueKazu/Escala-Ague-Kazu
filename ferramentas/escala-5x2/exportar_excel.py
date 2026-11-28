"""Gera a planilha Excel da escala: 15 abas, colaboradores na horizontal, datas na vertical.

Tudo o que é contagem ou conferência é fórmula: ao trocar uma sigla na lista
suspensa, os totais, alertas e cores se atualizam sozinhos.
"""

import datetime as dt

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

from modelo import DIAS, FECHADO, INDICE, d
from siglas import SIGLAS

RESTAURANTE = "Ague Kazu"
NOMES_DIA = ["SEG", "TER", "QUA", "QUI", "SEX", "SÁB", "DOM"]
MESES = {
    "Dez": ("Dezembro", "DEZEMBRO / 2026", [i for i, x in enumerate(DIAS) if x.month in (11, 12)]),
    "Jan": ("Janeiro", "JANEIRO / 2027", [i for i, x in enumerate(DIAS) if x.month == 1]),
}
ORDEM_ABAS = ["Bar", "Sushi", "Salão", "Cozinha", "Pia", "Refeitório"]

OBS_DATA = {
    d(30, 11): "Folga coletiva",
    d(25, 12): "Fechado",
    d(31, 12): "Folga coletiva (folga semanal)",
    d(1, 1): "Fechado",
    d(2, 1): "Folga coletiva (folga semanal)",
    d(3, 1): "Conta como domingo de folga",
}

COR = {
    "cinza": "D9D9D9", "cinza_claro": "F2F2F2", "rosa": "F9C6DD", "vermelho": "FF7B7B",
    "verde": "8FD18F", "laranja": "FFB25B", "azul": "BDD7EE", "titulo": "1F3A5F",
    "roxo": "7030A0", "amarelo": "FFFF00", "vinho": "C00000", "alerta": "FFC7CE",
    "manha": "FFF2CC", "noite": "DDEBF7",
}
COR_SIGLA = {s[0]: s[5] for s in SIGLAS}

fino = Side(style="thin", color="A6A6A6")
grosso = Side(style="medium", color="404040")
BORDA = Border(left=fino, right=fino, top=fino, bottom=fino)
CENTRO = Alignment(horizontal="center", vertical="center", wrap_text=True)
ESQ = Alignment(horizontal="left", vertical="center", wrap_text=True)

LINHA_GRUPO, LINHA_NOME, LINHA_HORARIO, LINHA_OBS = 4, 5, 6, 7
LINHA_1 = 8  # primeira data
COL_1 = 4  # primeira coluna de colaborador (D)

REGRAS = "'01 Regras e horários'"
SIGLA_INI = 6  # linhas da tabela de siglas na aba de regras
SIGLA_FIM = SIGLA_INI + len(SIGLAS) - 1
REF_SIGLAS = f"{REGRAS}!$A${SIGLA_INI}:$A${SIGLA_FIM}"
REF_HORAS = f"{REGRAS}!$E${SIGLA_INI}:$E${SIGLA_FIM}"
REF_META_SALAO = f"{REGRAS}!$C$18"
REF_META_MANHA = f"{REGRAS}!$C$19"
REF_META_NOITE = f"{REGRAS}!$C$20"


def cor(c):
    return PatternFill("solid", start_color=c, end_color=c)


def nome_aba(num, setor, mes):
    return f"{num:02d} {setor} – {MESES[mes][0]}"


def fmt(i):
    return DIAS[i].strftime("%d/%m")


def caixa(ws, linha, col, valor, negrito=False, fundo=None, tam=9, alinhar=CENTRO, cor_fonte=None):
    c = ws.cell(row=linha, column=col, value=valor)
    c.font = Font(name="Calibri", bold=negrito, size=tam, color=cor_fonte)
    c.alignment = alinhar
    c.border = BORDA
    if fundo:
        c.fill = cor(fundo)
    return c


def trab(ref):
    """Fórmula (texto) que é verdadeira quando a célula é um dia de trabalho."""
    return f'AND({ref}<>"F",{ref}<>"FE",{ref}<>"")'


def conta_trab(faixa):
    return f'SUMPRODUCT(({faixa}<>"F")*({faixa}<>"FE")*({faixa}<>""))'


def sem_operacao(r):
    return f'OR($C{r}="Fechado",LEFT($C{r},14)="Folga coletiva")'


def janela_fim_de_ano(r):
    return f"AND($A{r}>=DATE(2026,12,31),$A{r}<=DATE(2027,1,3))"


DIAS_SEM = {0: "SEG", 1: "TER", 2: "QUA", 3: "QUI", 4: "SEX", 5: "SÁB", 6: "DOM"}


def par_fixo(p):
    """Par de dias seguidos que a pessoa folga por regra (ex.: Edna sáb+dom)."""
    if len(p.dias_sem_trabalho) == 2:
        a, b = sorted(p.dias_sem_trabalho)
        return DIAS_SEM[a], DIAS_SEM[b]
    return None


# ---------------------------------------------------------------------------
# Aba 01: regras e horários
# ---------------------------------------------------------------------------
def aba_regras(wb, ocorrencias, premissas):
    ws = wb.active
    ws.title = "01 Regras e horários"
    ws["A1"] = f"{RESTAURANTE} · Escala 5x2 · Dezembro/2026 e Janeiro/2027"
    ws["A1"].font = Font(name="Calibri", bold=True, size=14, color=COR["titulo"])
    ws["A2"] = f"Regras, horários e premissas · atualizada em {dt.date.today():%d/%m/%Y}"
    ws["A2"].font = Font(name="Calibri", italic=True, size=9, color="595959")
    ws["A4"] = "Siglas e horários (as horas trabalhadas alimentam os totais de todas as abas)"
    ws["A4"].font = Font(name="Calibri", bold=True, size=11)
    for k, t in enumerate(["Sigla", "Descrição", "Horário", "Intervalo", "Horas trabalhadas", "Cor"]):
        caixa(ws, 5, k + 1, t, True, COR["cinza"])
    for k, (sig, desc, hor, interv, horas, c) in enumerate(SIGLAS):
        r = SIGLA_INI + k
        caixa(ws, r, 1, sig, True, c)
        caixa(ws, r, 2, desc, alinhar=ESQ)
        caixa(ws, r, 3, hor)
        caixa(ws, r, 4, interv)
        h = caixa(ws, r, 5, horas)
        h.number_format = '0.00" h"'
        caixa(ws, r, 6, "", fundo=c)
    ws.cell(row=SIGLA_FIM + 1, column=1,
            value="Horas em decimal (8,40 h = 8h24). Domingo: intervalo ainda a definir; adotado 1h "
                  "(8h24). Troque o valor da célula E10 e os totais se atualizam.").font = Font(name="Calibri", italic=True, size=8)

    ws["A17"] = "Parâmetros de cobertura"
    ws["A17"].font = Font(name="Calibri", bold=True, size=11)
    for r, (rot, val) in enumerate([("Salão: mínimo por período (almoço e jantar)", 5),
                                    ("Cozinha: meta do turno da manhã", 7),
                                    ("Cozinha: meta do turno da noite", 6)], start=18):
        caixa(ws, r, 1, rot, alinhar=ESQ)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        caixa(ws, r, 3, val, True, COR["cinza_claro"])

    r = 22
    ws.cell(row=r, column=1, value="Cores de alerta (formatação automática)").font = Font(name="Calibri", bold=True, size=11)
    alertas = [
        (COR["roxo"], "Restrição individual violada (domingo fixo, folga obrigatória, dobra proibida, dia sem trabalho)"),
        (COR["amarelo"], "6º dia seguido de trabalho ou mais"),
        (COR["vinho"], "Folga seguida de outra folga (evitar)"),
        (COR["alerta"], "Alerta de cobertura ou incompatibilidade nas colunas de controle diário"),
        (COR["rosa"], "Domingo (data e dia em rosa)"),
    ]
    for k, (c, t) in enumerate(alertas, start=r + 1):
        caixa(ws, k, 1, "", fundo=c)
        caixa(ws, k, 2, t, alinhar=ESQ)
        ws.merge_cells(start_row=k, start_column=2, end_row=k, end_column=6)

    r = r + len(alertas) + 2
    ws.cell(row=r, column=1, value="Datas especiais").font = Font(name="Calibri", bold=True, size=11)
    r += 1
    for k, t in enumerate(["Data", "Dia", "Determinação"]):
        caixa(ws, r, k + 1, t, True, COR["cinza"])
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=6)
    datas = [
        (d(30, 11), "Folga coletiva, contabilizada na semana", COR["vermelho"]),
        (d(25, 12), "Restaurante fechado, sem contabilizar como folga", COR["verde"]),
        (d(31, 12), "Folga coletiva, contabilizada como folga semanal", COR["vermelho"]),
        (d(1, 1), "Restaurante fechado, sem contabilizar como folga", COR["verde"]),
        (d(2, 1), "Folga coletiva, contabilizada como folga semanal", COR["vermelho"]),
        (d(3, 1), "Restaurante aberto. Quem folgar conta como domingo de folga de janeiro "
                  "(3ª folga da semana, exceção prevista)", COR["rosa"]),
    ]
    for data, txt, c in datas:
        r += 1
        caixa(ws, r, 1, data, fundo=c).number_format = "dd/mm/yyyy"
        caixa(ws, r, 2, NOMES_DIA[data.weekday()])
        caixa(ws, r, 3, txt, alinhar=ESQ)
        ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=6)

    r += 2
    ws.cell(row=r, column=1, value="Regras gerais").font = Font(name="Calibri", bold=True, size=11)
    regras = [
        "Regime 5x2: duas folgas por semana (segunda a domingo).",
        "Nunca mais de cinco dias seguidos de trabalho (a contagem continua de dezembro para janeiro).",
        "Evitar duas folgas seguidas, exceto as obrigatórias ou previamente determinadas.",
        "Homens: uma folga de domingo por mês. Mulheres: duas, de preferência alternadas (quinzenais).",
        "Aos domingos todos trabalham no horário especial (DOM 10:30–19:54).",
        "Dobra (D 11:45–23:00) somente quando necessária para manter a cobertura.",
        "Ordem de prioridade em conflitos: legislação > datas especiais > 5 dias seguidos > folgas semanais > "
        "folgas obrigatórias e restrições > domingos > mínimo por turno > incompatibilidades > "
        "equilíbrio das dobras > folgas seguidas e preferências.",
        "Nada é alterado em silêncio: o que não pôde ser atendido aparece na linha Pendências e nas colunas de alerta.",
    ]
    for t in regras:
        r += 1
        c = ws.cell(row=r, column=1, value="• " + t)
        c.alignment = ESQ
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
        ws.row_dimensions[r].height = 28 if len(t) > 90 else 15

    r += 2
    ws.cell(row=r, column=1, value="Premissas adotadas nesta versão (confirmar)").font = Font(name="Calibri", bold=True, size=11)
    for t in premissas:
        r += 1
        c = ws.cell(row=r, column=1, value="• " + t)
        c.alignment = ESQ
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
        ws.row_dimensions[r].height = 30 if len(t) > 95 else 15

    r += 2
    ws.cell(row=r, column=1,
            value="Situações que não puderam ser atendidas na montagem (conferência do gerador)").font = Font(name="Calibri", bold=True, size=11)
    r += 1
    for k, t in enumerate(["Tipo", "Setor", "Colaborador", "Data", "Regra", "Detalhe"]):
        caixa(ws, r, k + 1, t, True, COR["cinza"])
    for o in ocorrencias:
        if o["tipo"] == "Aceita":
            continue
        r += 1
        fundo = COR["alerta"] if o["tipo"] == "Exceção" else "FFF2CC"
        for k, chave in enumerate(["tipo", "setor", "pessoa", "data", "regra", "detalhe"]):
            caixa(ws, r, k + 1, o[chave], fundo=fundo if k == 0 else None, tam=8,
                  alinhar=ESQ if k >= 4 else CENTRO)
        ws.row_dimensions[r].height = 30 if len(o["detalhe"]) > 60 else 15

    for col, w in zip("ABCDEF", [12, 34, 14, 22, 30, 60]):
        ws.column_dimensions[col].width = w
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = 0.4


# ---------------------------------------------------------------------------
# Abas de setor
# ---------------------------------------------------------------------------
class Contexto:
    """Guarda endereços entre abas (sequência de dezembro, totais para o resumo...)."""

    def __init__(self):
        self.seq_fim = {}  # (setor, nome) -> "'aba'!$X$40"
        self.totais = {}  # (mes, setor, nome) -> {indicador: ref}
        self.controles = {}  # (mes, setor) -> {indicador: faixa}
        self.col_pessoa = {}  # (mes, setor, nome) -> letra
        self.aba = {}  # (mes, setor) -> nome da aba
        self.semana_dez = {}  # (setor, nome) -> faixa 28/12-31/12 na aba de dezembro


def aba_setor(wb, ctx, num, setor, mes, pessoas):
    titulo_mes, rotulo_mes, dias = MESES[mes]
    ws = wb.create_sheet(nome_aba(num, setor, mes))
    ctx.aba[(mes, setor)] = ws.title
    lista = list(pessoas.keys())
    n = len(lista)
    ult = LINHA_1 + len(dias) - 1
    col_fim = COL_1 + n - 1
    linha_de = {i: LINHA_1 + k for k, i in enumerate(dias)}
    col_de = {p: COL_1 + k for k, p in enumerate(lista)}
    for p in lista:
        ctx.col_pessoa[(mes, setor, p.nome)] = L(col_de[p])

    # Título
    ws["A1"] = f"ESCALA DE TRABALHO – {setor.upper()}"
    ws["A1"].font = Font(name="Calibri", bold=True, size=14, color=COR["titulo"])
    ws["A2"] = f"{rotulo_mes} · {RESTAURANTE} · atualizada em {dt.date.today():%d/%m/%Y}"
    ws["A2"].font = Font(name="Calibri", bold=True, size=10, color="595959")
    ws["A3"] = ("M 08:00–17:24 · N 13:30–22:48 · S 11:30–21:54 · D dobra 11:45–23:00 · "
                "DOM 10:30–19:54 · CM/CN cobertura · F folga · FE fechado")
    ws["A3"].font = Font(name="Calibri", size=8, italic=True)

    # Cabeçalho
    for col, txt in ((1, "Data"), (2, "Dia"), (3, "Observação")):
        caixa(ws, LINHA_GRUPO, col, txt, True, COR["cinza"])
        ws.merge_cells(start_row=LINHA_GRUPO, start_column=col, end_row=LINHA_OBS, end_column=col)
    grupos = []
    if setor == "Cozinha":
        manha = [p for p in lista if p.turno == "manha"]
        noite = [p for p in lista if p.turno == "noite"]
        grupos = [("TURNO DA MANHÃ", manha, COR["manha"]), ("TURNO DA NOITE", noite, COR["noite"])]
    else:
        grupos = [(setor.upper(), lista, COR["cinza"])]
    for rot, gp, c in grupos:
        a, b = col_de[gp[0]], col_de[gp[-1]]
        caixa(ws, LINHA_GRUPO, a, rot, True, c)
        if b > a:
            ws.merge_cells(start_row=LINHA_GRUPO, start_column=a, end_row=LINHA_GRUPO, end_column=b)
        for p in gp:
            caixa(ws, LINHA_NOME, col_de[p], p.nome, True, c, tam=10)
            caixa(ws, LINHA_HORARIO, col_de[p], p.horario, fundo=c, tam=8)
            caixa(ws, LINHA_OBS, col_de[p], p.observacao, fundo=c, tam=7)
    ws.row_dimensions[LINHA_OBS].height = 30

    # Datas e siglas
    for i in dias:
        r = linha_de[i]
        dom = DIAS[i].weekday() == 6
        fundo = COR["rosa"] if dom else COR["cinza"]
        caixa(ws, r, 1, DIAS[i], True, fundo).number_format = "dd/mm"
        caixa(ws, r, 2, NOMES_DIA[DIAS[i].weekday()], True, fundo)
        obs = OBS_DATA.get(DIAS[i], "")
        fundo_obs = COR["verde"] if i in FECHADO else (COR["vermelho"] if obs.startswith("Folga") else fundo)
        caixa(ws, r, 3, obs, fundo=fundo_obs, tam=7)
        for p in lista:
            caixa(ws, r, col_de[p], pessoas[p][i], tam=10)

    # Separação visual entre manhã e noite na cozinha
    if setor == "Cozinha":
        c0 = col_de[noite[0]]
        for r in range(LINHA_GRUPO, ult + 1):
            cel = ws.cell(row=r, column=c0)
            cel.border = Border(left=grosso, right=fino, top=fino, bottom=fino)

    faixa_siglas = f"{L(COL_1)}{LINHA_1}:{L(col_fim)}{ult}"
    dv = DataValidation(type="list", formula1='"M,N,S,D,DOM,CM,CN,F,FE"', allow_blank=True,
                        showErrorMessage=True, errorTitle="Sigla inválida",
                        error="Use M, N, S, D, DOM, CM, CN, F ou FE.")
    ws.add_data_validation(dv)
    dv.add(faixa_siglas)

    # ---------------- Controle diário (à direita) ----------------
    col_ctrl = col_fim + 2
    ctrl = controles_setor(setor, lista, col_de, linha_de, dias, ctx, mes)
    ctx.controles[(mes, setor)] = {}
    caixa(ws, LINHA_GRUPO, col_ctrl, "CONTROLE DIÁRIO", True, COR["cinza"])
    if len(ctrl) > 1:
        ws.merge_cells(start_row=LINHA_GRUPO, start_column=col_ctrl, end_row=LINHA_GRUPO,
                       end_column=col_ctrl + len(ctrl) - 1)
    for k, (rot, largura, montar, tipo) in enumerate(ctrl):
        c = col_ctrl + k
        caixa(ws, LINHA_NOME, c, rot, True, COR["cinza"], tam=8)
        ws.merge_cells(start_row=LINHA_NOME, start_column=c, end_row=LINHA_OBS, end_column=c)
        ws.column_dimensions[L(c)].width = largura
        for i in dias:
            r = linha_de[i]
            cel = caixa(ws, r, c, "=" + montar(r), tam=8,
                        alinhar=ESQ if tipo in ("alerta", "info") else CENTRO,
                        fundo=COR["cinza_claro"])
        faixa = f"{L(c)}{LINHA_1}:{L(c)}{ult}"
        ctx.controles[(mes, setor)][rot] = f"'{ws.title}'!{faixa}"
        topo = f"{L(c)}{LINHA_1}"
        if tipo == "alerta":
            ws.conditional_formatting.add(faixa, FormulaRule(
                formula=[f'LEN({topo})>0'], fill=cor(COR["alerta"]), font=Font(name="Calibri", color="9C0006", bold=True)))
        elif tipo == "cobertura":
            ws.conditional_formatting.add(faixa, FormulaRule(
                formula=[f'LEN({topo})>0'], fill=cor(COR["azul"]), font=Font(name="Calibri", bold=True)))
        elif isinstance(tipo, tuple) and tipo[0] == "minimo":
            ws.conditional_formatting.add(faixa, FormulaRule(
                formula=[f'AND(ISNUMBER({topo}),{topo}<{tipo[1]})'], fill=cor(COR["alerta"]),
                font=Font(name="Calibri", color="9C0006", bold=True)))
        elif tipo == "deficit":
            ws.conditional_formatting.add(faixa, FormulaRule(
                formula=[f'AND(ISNUMBER({topo}),{topo}>0)'], fill=cor(COR["alerta"]),
                font=Font(name="Calibri", color="9C0006", bold=True)))
        elif tipo == "descoberto":
            ws.conditional_formatting.add(faixa, FormulaRule(
                formula=[f'{topo}="DESCOBERTO"'], fill=cor(COR["alerta"]), font=Font(name="Calibri", color="9C0006", bold=True)))
    col_ctrl_fim = col_ctrl + len(ctrl) - 1

    # ---------------- Sequência de dias trabalhados (colunas auxiliares ocultas) ----------------
    col_seq = col_ctrl_fim + 2
    seq_de = {}
    for k, p in enumerate(lista):
        c = col_seq + k
        seq_de[p] = c
        ws.cell(row=LINHA_NOME, column=c, value=f"Seq. {p.nome}").font = Font(name="Calibri", size=7)
        anterior = ctx.seq_fim.get((setor, p.nome), "0") if mes == "Jan" else "0"
        for i in dias:
            r = linha_de[i]
            cel = L(col_de[p]) + str(r)
            prev = anterior if r == LINHA_1 else f"{L(c)}{r - 1}"
            ws.cell(row=r, column=c, value=f"=IF({trab(cel)},{prev}+1,0)").font = Font(name="Calibri", size=7)
        ctx.seq_fim[(setor, p.nome)] = f"'{ws.title}'!${L(c)}${ult}"
        ws.column_dimensions[L(c)].hidden = True

    # ---------------- Formatação condicional das siglas ----------------
    for p in lista:
        cl = L(col_de[p])
        faixa = f"{cl}{LINHA_1}:{cl}{ult}"
        top = f"{cl}{LINHA_1}"
        roxo = dict(fill=cor(COR["roxo"]), font=Font(name="Calibri", color="FFFFFF", bold=True))
        # 1. restrições individuais
        for i in p.domingos_fixos + p.folgas_fixas:
            if i in linha_de:
                ref = f"{cl}{linha_de[i]}"
                ws.conditional_formatting.add(ref, FormulaRule(formula=[f'{ref}<>"F"'], **roxo))
        for i in p.trabalho_fixo:
            if i in linha_de:
                ref = f"{cl}{linha_de[i]}"
                ws.conditional_formatting.add(ref, FormulaRule(formula=[f'{ref}="F"'], **roxo))
        if p.dias_sem_trabalho:
            dias_txt = ",".join(f'$B{LINHA_1}="{DIAS_SEM[w]}"' for w in sorted(p.dias_sem_trabalho))
            ws.conditional_formatting.add(faixa, FormulaRule(
                formula=[f"AND(OR({dias_txt}),{trab(top)})"], **roxo))
        if setor == "Cozinha" and not p.pode_dobrar:
            ws.conditional_formatting.add(faixa, FormulaRule(formula=[f'{top}="D"'], **roxo))
        if p.sem_dobra_semana:
            dias_txt = ",".join(f'$B{LINHA_1}="{DIAS_SEM[w]}"' for w in sorted(p.sem_dobra_semana))
            ws.conditional_formatting.add(faixa, FormulaRule(formula=[f'AND({top}="D",OR({dias_txt}))'], **roxo))
        # 2. sexto dia seguido
        seq_top = f"{L(seq_de[p])}{LINHA_1}"
        ws.conditional_formatting.add(faixa, FormulaRule(
            formula=[f"{seq_top}>5"], fill=cor(COR["amarelo"]), font=Font(name="Calibri", color="C00000", bold=True)))
        # 3. folgas seguidas
        excecao = f"NOT({janela_fim_de_ano(LINHA_1)})"
        par = par_fixo(p)
        if par:
            excecao += f',NOT(AND($B{LINHA_1 - 1}="{par[0]}",$B{LINHA_1}="{par[1]}"))'
        ws.conditional_formatting.add(faixa, FormulaRule(
            formula=[f'AND({top}="F",{cl}{LINHA_1 - 1}="F",{excecao})'],
            fill=cor(COR["vinho"]), font=Font(name="Calibri", color="FFFFFF", bold=True)))
    # 4. cores das siglas
    top = f"{L(COL_1)}{LINHA_1}"
    for sig in ("F", "FE", "D", "DOM", "CM", "CN"):
        ws.conditional_formatting.add(faixa_siglas, FormulaRule(
            formula=[f'{top}="{sig}"'], fill=cor(COR_SIGLA[sig]), font=Font(name="Calibri", bold=sig in ("F", "D"))))

    # ---------------- Totais por colaborador ----------------
    r = ult + 2
    mes_num = 12 if mes == "Dez" else 1
    rot_tot = [
        "Folgas mensais", "Dobras mensais", "Domingos de folga", "Meta de domingos de folga",
        "Dias trabalhados", "Dias de feriado fechado", "Horas trabalhadas", "Máximo de dias consecutivos",
        "Folgas seguidas", "Restrições violadas", "Semanas fora do padrão", "Pendências e irregularidades",
    ]
    lin = {rot: r + k for k, rot in enumerate(rot_tot)}
    for rot, rr in lin.items():
        caixa(ws, rr, 1, rot, True, COR["cinza"], alinhar=ESQ)
        ws.merge_cells(start_row=rr, start_column=1, end_row=rr, end_column=3)
    ws.row_dimensions[lin["Pendências e irregularidades"]].height = 75

    # Bloco de folgas por semana (logo abaixo dos totais)
    semanas = semanas_da_aba(mes, dias)
    r_sem = lin["Pendências e irregularidades"] + 2
    caixa(ws, r_sem, 1, "Folgas por semana (o padrão é 2)", True, COR["cinza"], alinhar=ESQ)
    ws.merge_cells(start_row=r_sem, start_column=1, end_row=r_sem, end_column=3)
    lin_sem = {}
    for k, (rot, idx, tipo) in enumerate(semanas, start=1):
        rr = r_sem + k
        lin_sem[rot] = (rr, idx, tipo)
        caixa(ws, rr, 1, rot, alinhar=ESQ, tam=8)
        ws.merge_cells(start_row=rr, start_column=1, end_row=rr, end_column=3)

    faixa_b = f"$B${LINHA_1}:$B${ult}"
    faixa_a = f"$A${LINHA_1}:$A${ult}"
    faixa_c = f"$C${LINHA_1}:$C${ult}"
    for p in lista:
        cl = L(col_de[p])
        col = f"{cl}{LINHA_1}:{cl}{ult}"
        ref = lambda rot: f"{cl}{lin[rot]}"  # noqa: E731

        # semanas
        termos_sem = []
        for rot, (rr, idx, tipo) in lin_sem.items():
            a, b = linha_de[idx[0]], linha_de[idx[-1]]
            f = f'COUNTIF({cl}{a}:{cl}{b},"F")'
            if tipo == "cruzada":
                f += f'+COUNTIF({ctx.semana_dez[(setor, p.nome)]},"F")'
            cel = caixa(ws, rr, col_de[p], "=" + f, tam=9)
            cref = f"{cl}{rr}"
            if tipo == "parcial":
                cel.font = Font(name="Calibri", size=9, italic=True, color="808080")
                continue
            if tipo == "cruzada" and not p.dias_sem_trabalho:
                ref03 = f"{cl}{linha_de[INDICE[d(3, 1)]]}"
                cond = f'AND({cref}<>2,NOT(AND({cref}=3,{ref03}="F")))'
            elif p.dias_sem_trabalho:
                # ausências fixas somam com as folgas coletivas: só falta de folga é problema
                cond = f"{cref}<2"
            else:
                cond = f"{cref}<>2"
            termos_sem.append(f"({cond})*1")
            ws.conditional_formatting.add(cref, FormulaRule(
                formula=[cond], fill=cor(COR["alerta"]), font=Font(name="Calibri", color="9C0006", bold=True)))
        if mes == "Dez":
            ult_sem = [x for x in lin_sem.values() if x[2] == "parcial"]
            if ult_sem:
                a = linha_de[ult_sem[0][1][0]]
                ctx.semana_dez[(setor, p.nome)] = f"'{ws.title}'!{cl}{a}:{cl}{ult}"

        # folgas seguidas (exceto janela de fim de ano e pares fixos)
        a1, a2 = f"{cl}{LINHA_1}:{cl}{ult - 1}", f"{cl}{LINHA_1 + 1}:{cl}{ult}"
        aa = f"$A${LINHA_1 + 1}:$A${ult}"
        excl = f"(1-({aa}>=DATE(2026,12,31))*({aa}<=DATE(2027,1,3)))"
        par = par_fixo(p)
        if par:
            excl += f'*(1-($B${LINHA_1}:$B${ult - 1}="{par[0]}")*($B${LINHA_1 + 1}:$B${ult}="{par[1]}"))'
        seguidas = f'SUMPRODUCT(({a1}="F")*({a2}="F")*{excl})'

        # restrições
        termos = []
        for i in p.domingos_fixos + p.folgas_fixas:
            if i in linha_de and i not in FECHADO:
                termos.append(f'({cl}{linha_de[i]}<>"F")')
        for i in p.trabalho_fixo:
            if i in linha_de:
                termos.append(f'({cl}{linha_de[i]}="F")')
        if p.dias_sem_trabalho:
            ds = "+".join(f'({faixa_b}="{DIAS_SEM[w]}")' for w in sorted(p.dias_sem_trabalho))
            termos.append(f'SUMPRODUCT(({ds})*({col}<>"F")*({col}<>"FE")*({col}<>""))')
        if setor == "Cozinha" and not p.pode_dobrar:
            termos.append(f'COUNTIF({col},"D")')
        if p.sem_dobra_semana:
            ds = "+".join(f'({faixa_b}="{DIAS_SEM[w]}")' for w in sorted(p.sem_dobra_semana))
            termos.append(f'SUMPRODUCT(({ds})*({col}="D"))')
        restr = "0+" + "+".join(termos) if termos else "0"

        meta_dom = p.domingos_mes if p.domingos_mes else "—"
        formulas = {
            "Folgas mensais": f'COUNTIF({col},"F")',
            "Dobras mensais": f'COUNTIF({col},"D")',
            "Domingos de folga": f'SUMPRODUCT(({faixa_b}="DOM")*({col}="F"))',
            "Dias trabalhados": conta_trab(col),
            "Dias de feriado fechado": f'COUNTIF({col},"FE")',
            "Horas trabalhadas": f"SUMPRODUCT(COUNTIF({col},{REF_SIGLAS}),{REF_HORAS})/24",
            "Máximo de dias consecutivos": f"MAX({L(seq_de[p])}{LINHA_1}:{L(seq_de[p])}{ult})",
            "Folgas seguidas": seguidas,
            "Restrições violadas": restr,
            "Semanas fora do padrão": "+".join(termos_sem) if termos_sem else "0",
        }
        for rot, f in formulas.items():
            caixa(ws, lin[rot], col_de[p], "=" + f, True)
        caixa(ws, lin["Meta de domingos de folga"], col_de[p], meta_dom)
        ws.cell(row=lin["Horas trabalhadas"], column=col_de[p]).number_format = "[h]:mm"

        extra = extras_pendencia(setor, p, col, faixa_a, faixa_b, faixa_c, mes_num)
        partes = (
            f'IF({ref("Máximo de dias consecutivos")}>5,"Mais de 5 dias seguidos. ","")'
            f'&IF({ref("Semanas fora do padrão")}>0,"Folgas semanais fora do padrão: "&{ref("Semanas fora do padrão")}&". ","")'
            f'&IF(AND(ISNUMBER({ref("Meta de domingos de folga")}),{ref("Domingos de folga")}<>{ref("Meta de domingos de folga")}),'
            f'"Domingos de folga: "&{ref("Domingos de folga")}&" (meta "&{ref("Meta de domingos de folga")}&"). ","")'
            f'&IF({ref("Restrições violadas")}>0,"Restrições violadas: "&{ref("Restrições violadas")}&". ","")'
            f'&IF({ref("Folgas seguidas")}>0,"Folgas seguidas: "&{ref("Folgas seguidas")}&". ","")'
            + extra
        )
        caixa(ws, lin["Pendências e irregularidades"], col_de[p], f'=IF(({partes})="","OK",{partes})', tam=7)
        pend = f"{cl}{lin['Pendências e irregularidades']}"
        ws.conditional_formatting.add(pend, FormulaRule(
            formula=[f'{pend}<>"OK"'], fill=cor(COR["alerta"]), font=Font(name="Calibri", color="9C0006", size=7)))
        ws.conditional_formatting.add(pend, FormulaRule(
            formula=[f'{pend}="OK"'], fill=cor("C6EFCE"), font=Font(name="Calibri", color="006100", bold=True)))
        for rot in ("Máximo de dias consecutivos",):
            x = ref(rot)
            ws.conditional_formatting.add(x, FormulaRule(formula=[f"{x}>5"], fill=cor(COR["amarelo"])))
        for rot in ("Restrições violadas",):
            x = ref(rot)
            ws.conditional_formatting.add(x, FormulaRule(formula=[f"{x}>0"], fill=cor(COR["alerta"])))

        ctx.totais[(mes, setor, p.nome)] = {rot: f"'{ws.title}'!{cl}{lin[rot]}" for rot in rot_tot}
        ctx.totais[(mes, setor, p.nome)]["_pessoa"] = p

    # Larguras e impressão
    ws.column_dimensions["A"].width = 7
    ws.column_dimensions["B"].width = 5
    ws.column_dimensions["C"].width = 14
    for p in lista:
        ws.column_dimensions[L(col_de[p])].width = 9.5 if n > 6 else 13
    ws.freeze_panes = ws.cell(row=LINHA_1, column=COL_1)
    ultima_linha = max(rr for rr, _, _ in lin_sem.values()) if lin_sem else lin["Pendências e irregularidades"]
    ws.print_area = f"A1:{L(col_ctrl_fim)}{ultima_linha}"
    ws.print_title_rows = f"{LINHA_GRUPO}:{LINHA_OBS}"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = 0.25
    ws.page_margins.top = ws.page_margins.bottom = 0.4
    ws.oddFooter.center.text = "&8Página &P de &N · &A"
    return ws


def semanas_da_aba(mes, dias):
    """Lista (rótulo, índices de dias nesta aba, tipo) das semanas seg–dom da aba."""
    saida = []
    blocos = {}
    for i in dias:
        seg = DIAS[i] - dt.timedelta(DIAS[i].weekday())
        blocos.setdefault(seg, []).append(i)
    for seg, idx in blocos.items():
        dom = seg + dt.timedelta(6)
        rot = f"Semana {seg:%d/%m} a {dom:%d/%m}"
        if len(idx) == 7:
            tipo = "inteira"
        elif mes == "Dez":
            tipo = "parcial"
            rot += " (parcial; total na aba de janeiro)"
        else:
            tipo = "cruzada"
            rot += " (inclui dezembro)"
        saida.append((rot, idx, tipo))
    return saida


def extras_pendencia(setor, p, col, faixa_a, faixa_b, faixa_c, mes_num):
    nao_coletiva = f'(LEFT({faixa_c},14)<>"Folga coletiva")'
    if setor == "Cozinha" and p.nome == "Miro":
        segs = f'SUMPRODUCT(({faixa_b}="SEG")*({col}="F")*(MONTH({faixa_a})={mes_num})*{nao_coletiva})'
        return f'&IF({segs}<>2,"Segundas de folga: "&{segs}&" (meta 2). ","")'
    if setor == "Salão" and p.nome == "Marcos":
        n = f'SUMPRODUCT((({faixa_b}="SEG")+({faixa_b}="TER"))*({col}="F")*{nao_coletiva})'
        return f'&IF({n}>0,"Folga em seg/ter: "&{n}&". ","")'
    if setor == "Refeitório":
        n = f'SUMPRODUCT(({faixa_b}="SÁB")*({col}="F")*{nao_coletiva})'
        return f'&IF({n}>0,"Folga no sábado: "&{n}&". ","")'
    return ""


def controles_setor(setor, lista, col_de, linha_de, dias, ctx, mes):
    """Colunas de controle diário: (rótulo, largura, montar(linha) -> fórmula, tipo)."""
    por = {p.nome: p for p in lista}
    c = lambda nome: L(col_de[por[nome]])  # noqa: E731
    so = sem_operacao

    if setor in ("Bar", "Sushi"):
        a, b = lista[0].nome, lista[1].nome

        def alerta(r):
            A, B = f"{c(a)}{r}", f"{c(b)}{r}"
            return (f'IF({so(r)},"",TRIM(IF(AND({A}="F",{B}="F"),"Folgas simultâneas. ","")'
                    f'&IF(AND($B{r}<>"DOM",{A}="F",{B}<>"F",{B}<>"D"),"{b} deveria dobrar. ","")'
                    f'&IF(AND($B{r}<>"DOM",{B}="F",{A}<>"F",{A}<>"D"),"{a} deveria dobrar. ","")))')

        def info(r):
            A, B = f"{c(a)}{r}", f"{c(b)}{r}"
            return f'IF(AND({A}="F",{B}="D"),"08:00–11:45 sem cobertura","")'
        f0, f1 = L(col_de[lista[0]]), L(col_de[lista[-1]])
        return [
            ("Em serviço", 8, lambda r: f'IF({so(r)},"",{conta_trab(f"{f0}{r}:{f1}{r}")})', "num"),
            ("Alerta", 24, alerta, "alerta"),
            ("Observação de cobertura", 22, info, "info"),
        ]

    if setor == "Salão":
        sal = [p for p in lista if p.turno == "salao"]
        s0, s1 = L(col_de[sal[0]]), L(col_de[sal[-1]])
        ju = c("Juliana")

        def almoco(r):
            return f'IF({so(r)},"",{conta_trab(f"{s0}{r}:{s1}{r}")}+IF({trab(f"{ju}{r}")},1,0))'

        def jantar(r):
            return f'IF({so(r)},"",{conta_trab(f"{s0}{r}:{s1}{r}")})'
        col_ctrl = col_de[lista[-1]] + 2
        ca, cj = L(col_ctrl), L(col_ctrl + 1)

        def alerta(r):
            return (f'IF({so(r)},"",IF(OR({ca}{r}<{REF_META_SALAO},{cj}{r}<{REF_META_SALAO}),'
                    f'IF(OR($B{r}="SEX",$B{r}="SÁB",$B{r}="DOM"),"Abaixo do mínimo (sex–dom é prioridade)",'
                    f'"Abaixo do mínimo"),""))')

        def incompat(r):
            partes = []
            for x, y in (("Elaine", "Marcos"), ("Adriano", "Guilherme")):
                partes.append(f'IF(AND({c(x)}{r}="F",{c(y)}{r}="F"),"{x} e {y} de folga. ","")')
            return f'IF({so(r)},"",TRIM({"&".join(partes)}))'
        return [
            ("Total almoço", 8, almoco, ("minimo", REF_META_SALAO)),
            ("Total jantar", 8, jantar, ("minimo", REF_META_SALAO)),
            ("Alerta de cobertura", 22, alerta, "alerta"),
            ("Incompatibilidade de folgas", 24, incompat, "alerta"),
        ]

    if setor == "Cozinha":
        manha = [p for p in lista if p.turno == "manha"]
        noite = [p for p in lista if p.turno == "noite"]
        m0, m1 = L(col_de[manha[0]]), L(col_de[manha[-1]])
        n0, n1 = L(col_de[noite[0]]), L(col_de[noite[-1]])
        base = col_de[lista[-1]] + 2
        cm, cn, dm, dn, tm, tn = (L(base + k) for k in range(6))

        def deficit(r):
            return (f'IF({so(r)},"",IF($B{r}="DOM",MAX(0,{REF_META_MANHA}+{REF_META_NOITE}-{tm}{r}-{tn}{r}),'
                    f'MAX(0,{REF_META_MANHA}-{tm}{r})+MAX(0,{REF_META_NOITE}-{tn}{r})))')

        def alerta(r):
            trio = "+".join(f'({c(x)}{r}="F")' for x in ("Rafael", "Miro", "Chef"))
            return (f'IF({so(r)},"",TRIM(IF(COUNTIF({m0}{r}:{m1}{r},"F")>=3,"3 ou mais folgas na manhã. ","")'
                    f'&IF({trio}=3,"Rafael, Miro e Chef de folga. ",IF({trio}=2,"Dois entre Rafael, Miro e Chef de folga. ",""))'
                    f'&IF(AND({c("Rafael")}{r}="F",{c("Felix")}{r}="F"),"Rafael e Felix de folga. ","")'
                    f'&IF(AND($B{r}<>"DOM",COUNTIF({m0}{r}:{m1}{r},"F")>COUNTIF({n0}{r}:{n1}{r},"D")),"08:00–11:45 com menos gente. ","")))')
        return [
            ("Colaboradores da manhã", 9, lambda r: f'IF({so(r)},"",{conta_trab(f"{m0}{r}:{m1}{r}")})', "num"),
            ("Colaboradores da noite", 9, lambda r: f'IF({so(r)},"",{conta_trab(f"{n0}{r}:{n1}{r}")})', "num"),
            ("Dobras da manhã (vindas da noite)", 9, lambda r: f'IF({so(r)},"",COUNTIF({n0}{r}:{n1}{r},"D"))', "num"),
            ("Dobras da noite (vindas da manhã)", 9, lambda r: f'IF({so(r)},"",COUNTIF({m0}{r}:{m1}{r},"D"))', "num"),
            ("Total efetivo manhã (meta 7)", 9, lambda r: f'IF({so(r)},"",{cm}{r}+{dm}{r})', ("minimo", REF_META_MANHA)),
            ("Total efetivo noite (meta 6)", 9, lambda r: f'IF({so(r)},"",{cn}{r}+{dn}{r})', ("minimo", REF_META_NOITE)),
            ("Déficit operacional", 9, deficit, "deficit"),
            ("Alertas e incompatibilidades", 30, alerta, "alerta"),
        ]

    if setor == "Pia":
        I, C, Da = c("Ilma"), c("Claudia"), c("Daniel")

        def manha(r):
            return (f'IF({so(r)},"",IF($B{r}="DOM",IF(COUNTIF({I}{r}:{Da}{r},"DOM")>0,"OK","DESCOBERTO"),'
                    f'IF(OR({I}{r}="M",{I}{r}="D",{Da}{r}="CM",{Da}{r}="D"),"OK","DESCOBERTO")))')

        def noite(r):
            return (f'IF({so(r)},"",IF($B{r}="DOM",IF(COUNTIF({I}{r}:{Da}{r},"DOM")>0,"OK","DESCOBERTO"),'
                    f'IF(OR({C}{r}="N",{C}{r}="D",{C}{r}="CN",{Da}{r}="N",{Da}{r}="CN",{Da}{r}="D",{I}{r}="D"),'
                    f'"OK","DESCOBERTO")))')

        def alerta(r):
            return (f'IF({so(r)},"",TRIM(IF(AND({I}{r}="F",{C}{r}="F"),"Ilma e Claudia de folga. ","")'
                    f'&IF(AND({Da}{r}="F",OR({I}{r}="F",{C}{r}="F")),"Daniel de folga junto. ","")'
                    f'&IF(AND($B{r}<>"DOM",OR({Da}{r}="D",{C}{r}="D")),"Dobra: 08:00–11:45 sem cobertura. ","")))')
        return [
            ("Turno da manhã", 11, manha, "descoberto"),
            ("Turno da noite", 11, noite, "descoberto"),
            ("Alerta", 28, alerta, "alerta"),
        ]

    if setor == "Refeitório":
        J = c("Joelma")
        aba_coz = ctx.aba[(mes, "Cozinha")]
        raf = ctx.col_pessoa[(mes, "Cozinha", "Rafael")]
        base = col_de[lista[-1]] + 2
        cr = L(base)

        def alerta(r):
            return (f'IF({so(r)},"",TRIM(IF(AND({J}{r}="F",{cr}{r}="F"),"Folga junto com Rafael (cozinha). ","")'
                    f'&IF(AND({J}{r}="F",$B{r}="SÁB"),"Folga no sábado. ","")))')
        return [
            ("Rafael (cozinha)", 10, lambda r: f"'{aba_coz}'!{raf}{r}", "num"),
            ("Cobertura do refeitório", 20,
             lambda r: f'IF({so(r)},"",IF({J}{r}="F","Definir substituto(a)",""))', "cobertura"),
            ("Alerta", 26, alerta, "alerta"),
        ]
    return []


# ---------------------------------------------------------------------------
# Resumo geral
# ---------------------------------------------------------------------------
def aba_resumo(wb, ctx, num, mes, setores):
    ws = wb.create_sheet(f"{num:02d} Resumo geral – {MESES[mes][0]}")
    ws["A1"] = f"RESUMO GERAL – {MESES[mes][1]}"
    ws["A1"].font = Font(name="Calibri", bold=True, size=14, color=COR["titulo"])
    ws["A2"] = f"{RESTAURANTE} · valores puxados das abas de cada setor (atualizam sozinhos)"
    ws["A2"].font = Font(name="Calibri", italic=True, size=9, color="595959")
    cab = ["Setor", "Colaborador", "Horário", "Folgas", "Dobras", "Domingos de folga", "Meta domingos",
           "Dias trabalhados", "Feriado fechado", "Horas trabalhadas", "Máx. dias seguidos",
           "Semanas fora do padrão", "Pendências e irregularidades"]
    chaves = [None, None, None, "Folgas mensais", "Dobras mensais", "Domingos de folga",
              "Meta de domingos de folga", "Dias trabalhados", "Dias de feriado fechado", "Horas trabalhadas",
              "Máximo de dias consecutivos", "Semanas fora do padrão", "Pendências e irregularidades"]
    for k, t in enumerate(cab, start=1):
        caixa(ws, 4, k, t, True, COR["cinza"], tam=8)
    ws.row_dimensions[4].height = 30
    r = 5
    for setor, lista in setores:
        for p in lista:
            t = ctx.totais[(mes, setor, p.nome)]
            caixa(ws, r, 1, setor, tam=8)
            caixa(ws, r, 2, p.nome, True, tam=9)
            caixa(ws, r, 3, p.horario, tam=8)
            for k, ch in enumerate(chaves[3:], start=4):
                cel = caixa(ws, r, k, f"={t[ch]}", tam=8, alinhar=ESQ if k == 13 else CENTRO)
                if ch == "Horas trabalhadas":
                    cel.number_format = "[h]:mm"
            pend = f"M{r}"
            ws.conditional_formatting.add(pend, FormulaRule(
                formula=[f'{pend}<>"OK"'], fill=cor(COR["alerta"]), font=Font(name="Calibri", color="9C0006", size=8)))
            ws.conditional_formatting.add(pend, FormulaRule(
                formula=[f'{pend}="OK"'], fill=cor("C6EFCE"), font=Font(name="Calibri", color="006100", bold=True, size=8)))
            r += 1
    fim_pessoas = r - 1
    caixa(ws, r, 2, "Total", True, COR["cinza"])
    for k in (4, 5, 8, 9):
        caixa(ws, r, k, f"=SUM({L(k)}5:{L(k)}{fim_pessoas})", True, COR["cinza"])
    cel = caixa(ws, r, 10, f"=SUM(J5:J{fim_pessoas})", True, COR["cinza"])
    cel.number_format = "[h]:mm"

    # Indicadores por setor
    r += 3
    ws.cell(row=r, column=1, value="Indicadores por setor").font = Font(name="Calibri", bold=True, size=11)
    r += 1
    for k, t in enumerate(["Setor", "Indicador", "Valor"], start=1):
        caixa(ws, r, {1: 1, 2: 2, 3: 7}[k], t, True, COR["cinza"])
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
    ctr = lambda s, rot: ctx.controles[(mes, s)][rot]  # noqa: E731
    indicadores = [
        ("Bar", "Dias com alerta (folga simultânea ou dobra faltando)", f'=COUNTIF({ctr("Bar", "Alerta")},"?*")'),
        ("Sushi", "Dias com alerta (folga simultânea ou dobra faltando)", f'=COUNTIF({ctr("Sushi", "Alerta")},"?*")'),
        ("Salão", "Dias abaixo do mínimo (almoço ou jantar)", f'=COUNTIF({ctr("Salão", "Alerta de cobertura")},"Abaixo*")'),
        ("Salão", "Dias abaixo do mínimo de sexta a domingo", f'=COUNTIF({ctr("Salão", "Alerta de cobertura")},"*sex–dom*")'),
        ("Salão", "Dias com incompatibilidade de folgas", f'=COUNTIF({ctr("Salão", "Incompatibilidade de folgas")},"?*")'),
        ("Cozinha", "Soma do déficit operacional (pessoas × dia)", f'=SUM({ctr("Cozinha", "Déficit operacional")})'),
        ("Cozinha", "Dias com déficit", f'=COUNTIF({ctr("Cozinha", "Déficit operacional")},">0")'),
        ("Cozinha", "Dias com alerta ou incompatibilidade", f'=COUNTIF({ctr("Cozinha", "Alertas e incompatibilidades")},"?*")'),
        ("Pia", "Turnos descobertos (manhã + noite)",
         f'=COUNTIF({ctr("Pia", "Turno da manhã")},"DESCOBERTO")+COUNTIF({ctr("Pia", "Turno da noite")},"DESCOBERTO")'),
        ("Pia", "Dias com alerta", f'=COUNTIF({ctr("Pia", "Alerta")},"?*")'),
        ("Refeitório", "Dias em que o refeitório precisa de substituto(a)",
         f'=COUNTIF({ctr("Refeitório", "Cobertura do refeitório")},"Definir*")'),
        ("Refeitório", "Dias com alerta", f'=COUNTIF({ctr("Refeitório", "Alerta")},"?*")'),
        ("Todos", "Colaboradores com pendência", f'=COUNTIF(M5:M{fim_pessoas},"<>OK")'),
    ]
    for setor, rot, f in indicadores:
        r += 1
        caixa(ws, r, 1, setor, tam=9)
        caixa(ws, r, 2, rot, alinhar=ESQ, tam=9)
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
        caixa(ws, r, 7, f, True)
        ws.conditional_formatting.add(f"G{r}", FormulaRule(formula=[f"G{r}>0"], fill=cor(COR["alerta"])))
        ws.conditional_formatting.add(f"G{r}", FormulaRule(formula=[f"G{r}=0"], fill=cor("C6EFCE")))

    larguras = [10, 13, 12, 7, 7, 9, 8, 9, 8, 9, 9, 9, 60]
    for k, w in enumerate(larguras, start=1):
        ws.column_dimensions[L(k)].width = w
    ws.freeze_panes = "C5"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "4:4"
    ws.page_margins.left = ws.page_margins.right = 0.3


def gerar_excel(caminho, siglas, setores, ocorrencias, premissas):
    """siglas: {setor: {pessoa: [sigla por dia]}}; setores: [(setor, [pessoas])]."""
    wb = Workbook()
    aba_regras(wb, ocorrencias, premissas)
    ctx = Contexto()
    num = 2
    for mes in ("Dez", "Jan"):
        for setor in ORDEM_ABAS:
            aba_setor(wb, ctx, num, setor, mes, siglas[setor])
            num += 1
        aba_resumo(wb, ctx, num, mes, setores)
        num += 1
    wb.calculation.fullCalcOnLoad = True
    wb.save(caminho)
    return len(wb.sheetnames)
