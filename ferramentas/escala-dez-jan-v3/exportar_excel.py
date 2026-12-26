"""Monta o Excel: uma aba por setor, com a descrição em cima e os dois meses embaixo."""

import math

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

from conferencia import horario
from modelo import DEZ, GERAIS, FERIADOS, JAN, MANHA, NOMES_DIA, SETORES, dom
from textos import CENARIOS, CONTAGEM_TXT, GERAIS_TXT, LEGENDA, blocos, cab_pessoas, datas_txt, rotulos_contagem, tabela_pessoas, titulo

CORES = {"data": "D9D9D9", "F": "E53935", "X": "66BB6A", "B": "FFA726", "DOM": "F8BBD9",
         "T": "FFFFFF", "total": "F2F2F2", "titulo": "1F3A5F"}
FONTE = "Arial"
fino = Side(style="thin", color="A6A6A6")
BORDA = Border(left=fino, right=fino, top=fino, bottom=fino)
CENTRO = Alignment(horizontal="center", vertical="center", wrap_text=True)
ESQ = Alignment(horizontal="left", vertical="center", wrap_text=True)
MESES = [("Dezembro/2026", DEZ), ("Janeiro/2027", JAN)]
ULT = 1 + 31 + 2  # nome, dias, folgas e dobras


def texto_cor(p, cod, x):
    if cod == "F":
        return "FOLGA", "F"
    if cod == "X":
        return "FER", "X"
    h = horario(p, cod, x)
    return f"{h[0]}\n{h[1]}", "B" if cod == "B" else "DOM" if dom(x) else "T"


def cel(ws, r, c, v, cor=None, negrito=False, tam=9, fcor="000000", al=CENTRO, borda=True, ate=None):
    x = ws.cell(r, c, v)
    x.font = Font(name=FONTE, size=tam, bold=negrito, color=fcor)
    x.alignment = al
    for k in range(c, (ate or c) + 1):
        y = ws.cell(r, k)
        if cor:
            y.fill = PatternFill("solid", start_color=CORES[cor], end_color=CORES[cor])
        if borda:
            y.border = BORDA
    if ate and ate > c:
        ws.merge_cells(start_row=r, start_column=c, end_row=r, end_column=ate)
    return x


def altura(ws, r, txt, chars, tam=13.5):
    ws.row_dimensions[r].height = max(16, tam * math.ceil(len(txt) / chars) + 3)


def legenda(ws, r):
    c = 2
    cel(ws, r, 1, "Cores", negrito=True, al=ESQ, borda=False)
    for cor, t in LEGENDA:
        cel(ws, r, c, t, cor, True, 9, "FFFFFF" if cor == "F" else "000000", ate=c + 5)
        c += 6
    ws.row_dimensions[r].height = 20


def aba_setor(wb, s, e, atencao, meses):
    ws = wb.create_sheet(s.nome)
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 17
    for c in range(2, 33):
        ws.column_dimensions[L(c)].width = 6.6
    ws.column_dimensions[L(33)].width = ws.column_dimensions[L(34)].width = 8.5
    cel(ws, 1, 1, f"{s.nome} · Escala 5x2 · {titulo(meses)}", negrito=True, tam=16,
        fcor=CORES["titulo"], al=Alignment(vertical="center"), borda=False)
    ws.row_dimensions[1].height = 28
    legenda(ws, 2)
    r = 4
    for tit, linhas in blocos(s, e, atencao, meses):
        cel(ws, r, 1, tit, "data", True, 10, al=Alignment(vertical="top", wrap_text=True))
        txt = "\n".join("• " + t for t in linhas)
        cel(ws, r, 2, txt, tam=10, al=Alignment(vertical="top", wrap_text=True), ate=ULT)
        ws.row_dimensions[r].height = 14 * sum(math.ceil(len(t) / 185) for t in linhas) + 6
        r += 1
    r += 1
    # pessoas: colunas de largura diferente, montadas com células mescladas
    faixas = [(1, 1), (2, 3), (4, 8), (9, 14), (15, 20), (21, 26), (27, 34)]
    if len(meses) == 1:
        faixas = [(1, 1), (2, 3), (4, 12), (13, 22), (23, 34)]
    for i, linha in enumerate([cab_pessoas(meses)] + tabela_pessoas(s, e, meses)):
        for j, (v, (a, b)) in enumerate(zip(linha, faixas)):
            cel(ws, r, a, v, "data" if i == 0 else None, i == 0 or j == 0, 9, al=CENTRO if i == 0 else ESQ, ate=b)
        ws.row_dimensions[r].height = 18 if i == 0 else 27
        r += 1

    for nome_mes, mes in meses:
        r += 1
        cel(ws, r, 1, f"{s.nome} · {nome_mes}", negrito=True, tam=13, fcor=CORES["titulo"],
            al=Alignment(vertical="center"), borda=False)
        ws.row_dimensions[r].height = 24
        h1, h2 = r + 1, r + 2
        cel(ws, h1, 1, "Funcionário", "data", True)
        cel(ws, h2, 1, None, "data")
        ws.merge_cells(start_row=h1, start_column=1, end_row=h2, end_column=1)
        for i, x in enumerate(mes):
            cel(ws, h1, 2 + i, f"{x:%d/%m}", "data", True)
            cel(ws, h2, 2 + i, NOMES_DIA[x.weekday()], "DOM" if dom(x) else "data", True)
        for c, t in ((33, "Total de folgas"), (34, "Total de dobras")):
            cel(ws, h1, c, t, "data", True, 8)
            cel(ws, h2, c, None, "data")
            ws.merge_cells(start_row=h1, start_column=c, end_row=h2, end_column=c)
        r = h2
        lin = {}
        for p in s.pessoas:
            r += 1
            lin[p.nome] = r
            cel(ws, r, 1, p.nome, negrito=True, tam=10, al=ESQ)
            for i, x in enumerate(mes):
                t, cor = texto_cor(p, e[p.nome][x], x)
                cel(ws, r, 2 + i, t, cor, cor in "FXB", 8, "FFFFFF" if cor == "F" else "000000")
            fx = f"B{r}:AF{r}"
            cel(ws, r, 33, f'=COUNTIF({fx},"FOLGA")', "total", True, 10)
            cel(ws, r, 34, f'=COUNTIF({fx},"*23:00")', "total", True, 10)
            ws.row_dimensions[r].height = 26
        ini, fim = h2 + 1, r
        for k, rot in enumerate(rotulos_contagem(s)):
            r += 1
            cel(ws, r, 1, rot, "total", True, 9, al=ESQ)
            for i, x in enumerate(mes):
                c = L(2 + i)
                tudo = f"{c}{ini}:{c}{fim}"
                if x in GERAIS or x in FERIADOS:
                    v = "–"
                elif s.nome == "Cozinha" and not dom(x):
                    m = [lin[p.nome] for p in s.pessoas if p.horario == MANHA]
                    n = [lin[p.nome] for p in s.pessoas if p.horario != MANHA]
                    a, b = (m, n) if k == 0 else (n, m)
                    a, b = f"{c}{a[0]}:{c}{a[-1]}", f"{c}{b[0]}:{c}{b[-1]}"
                    v = f'=ROWS({a})-COUNTIF({a},"FOLGA")+COUNTIF({b},"*23:00")'
                elif s.nome == "Salão" and not dom(x):
                    sem_j = f"{c}{ini + 1}:{c}{fim}"
                    v = f'=ROWS({sem_j})-COUNTIF({sem_j},"FOLGA")'
                else:
                    v = f'=ROWS({tudo})-COUNTIF({tudo},"FOLGA")'
                cel(ws, r, 2 + i, v, "total", True)
            for c, cod in ((33, "AG"), (34, "AH")):
                cel(ws, r, c, f"=SUM({cod}{ini}:{cod}{fim})" if k == 0 else None, "total", True, 10)
            ws.row_dimensions[r].height = 18
        if s.nome in CONTAGEM_TXT:
            r += 1
            cel(ws, r, 1, CONTAGEM_TXT[s.nome], tam=9, al=Alignment(vertical="center"), borda=False)
        r += 1
    ws.freeze_panes = "B2"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = 0.3
    ws.page_margins.top = ws.page_margins.bottom = 0.4
    # quebra de página antes das tabelas dos meses
    from openpyxl.worksheet.pagebreak import Break
    for q in range(1, ws.max_row):
        v = ws.cell(q, 1).value
        if v == f"{s.nome} · {meses[0][0]}" or (len(s.pessoas) > 6 and v == f"{s.nome} · Janeiro/2027"):
            ws.row_breaks.append(Break(id=q - 1))


def aba_resumo(wb, escala, atencao, meses):
    ws = wb.active
    ws.title = "Resumo"
    ws.sheet_view.showGridLines = False
    for c, w in zip("ABCDEFG", (16, 16, 18, 14, 14, 14, 14)):
        ws.column_dimensions[c].width = w
    ws.column_dimensions["H"].width = 40
    livre = Alignment(vertical="center")
    cel(ws, 1, 1, f"Escala 5x2 · {titulo(meses)}", negrito=True, tam=16, fcor=CORES["titulo"], al=livre, borda=False)
    ws.row_dimensions[1].height = 28
    r = 3
    for cor, t in LEGENDA:
        cel(ws, r, 1, t, cor, True, 10, "FFFFFF" if cor == "F" else "000000", ESQ, ate=3)
        r += 1
    r += 1
    cel(ws, r, 1, "Cenários comparados", negrito=True, tam=11, fcor=CORES["titulo"], al=livre, borda=False)
    for i, linha in enumerate(CENARIOS):
        r += 1
        for v, (a, b) in zip(linha, ((1, 2), (3, 4), (5, 7), (8, 8))):
            cel(ws, r, a, v, "data" if i == 0 else "X" if a == 5 else None, i == 0 or a in (1, 5), 10, al=ESQ, ate=b)
        ws.row_dimensions[r].height = 32
    r += 1
    for tit, ls in [("Regras gerais", GERAIS_TXT), ("Datas especiais", datas_txt(meses))] + [
            (f"Pontos de atenção · {s}", ls) for s, ls in atencao.items() if ls]:
        r += 1
        cel(ws, r, 1, tit, negrito=True, tam=11, fcor=CORES["titulo"], al=livre, borda=False)
        for t in ls:
            r += 1
            cel(ws, r, 1, "• " + t, tam=10, al=Alignment(wrap_text=True, vertical="top"), borda=False, ate=8)
            altura(ws, r, t, 140)
        r += 1
    r += 1
    cel(ws, r, 1, "Totais por funcionário", negrito=True, tam=11, fcor=CORES["titulo"], al=livre, borda=False)
    r += 1
    for c, t in enumerate(["Setor", "Funcionário", "Horário"] + [f"{c} {n[:3].lower()}" for n, _ in meses for c in ("Folgas", "Dobras")], 1):
        cel(ws, r, c, t, "data", True, 10)
    for s in SETORES:
        alvo = wb[s.nome]
        achadas = {}
        for q in range(1, alvo.max_row + 1):
            v = alvo.cell(q, 33).value
            if isinstance(v, str) and v.startswith("=COUNTIF"):
                achadas.setdefault(alvo.cell(q, 1).value, []).append(q)
        for p in s.pessoas:
            r += 1
            vals = [s.nome, p.nome, f"{p.horario[0]}–{p.horario[1]}"] + [
                f"='{s.nome}'!{c}{q}" for q in achadas[p.nome] for c in ("AG", "AH")]
            for c, v in enumerate(vals, 1):
                cel(ws, r, c, v, negrito=c == 2, tam=10, al=ESQ if c < 4 else CENTRO)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def gerar_excel(caminho, escala, atencao, setores, meses=MESES):
    wb = Workbook()
    for s in setores:
        aba_setor(wb, s, escala[s.nome], atencao[s.nome], meses)
    if len(setores) > 1:
        aba_resumo(wb, escala, atencao, meses)
    else:
        del wb["Sheet"]
    wb.save(caminho)
