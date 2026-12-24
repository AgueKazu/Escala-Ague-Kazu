"""Gera a contagem de estoque de fim de ano: um Excel geral e uma folha em Word por setor."""

import datetime
import sys
import unicodedata
from pathlib import Path

import xlsxwriter
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as VA
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from produtos import SETORES, UNIDADES, itens

DATA = datetime.date(2026, 12, 31)
SAIDA = Path(__file__).resolve().parents[2] / "contagens" / "2026-12"
AZUL, CREME, CINZA, AMARELO = "1F3A5F", "F4F1EA", "D9D9D9", "FFF9DB"
EXTRAS_EXCEL, EXTRAS_WORD = 25, 10
PRIMEIRA = 5  # primeira linha da lista nas abas

COMO = ("Conte só o que está no setor. Anote o total em kg ou em un (unidade, pacote, garrafa ou caixa). "
        "Se não tiver o produto, escreva 0.")


def sem_acento(t):
    return unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()


# ------------------------------- Excel -------------------------------
def excel(caminho):
    wb = xlsxwriter.Workbook(str(caminho))

    def f(**k):
        return wb.add_format({"font_name": "Arial", "font_size": 12, "valign": "vcenter", **k})

    b = {"border": 1, "border_color": "#A6A6A6"}
    dig = {**b, "bg_color": "#" + AMARELO}
    titulo = f(bold=True, font_size=16, font_color="#" + AZUL)
    cab = f(bold=True, font_color="white", bg_color="#" + AZUL, align="center", **b)
    faixa = f(bold=True, font_color="#" + AZUL, bg_color="#" + CREME, **b)
    txt, txt_dig = f(**b), f(**dig)
    num, un = f(num_format="#,##0.###", align="center", bold=True, **dig), f(align="center", **dig)
    inteiro = f(align="center", num_format="0", **b)
    tot, tot_n = (f(bold=True, bg_color="#" + CINZA, align=al, **b) for al in ("left", "center"))
    link = f(font_color="#" + AZUL, underline=1, bold=True, **b)
    data = f(num_format="dd/mm/yyyy", align="left", bold=True)
    alerta = wb.add_format({"bg_color": "#FFD9A0"})

    rs = wb.add_worksheet("Resumo")
    abas = {s: wb.add_worksheet(s) for s in SETORES}
    rs.hide_gridlines(2)
    rs.set_column("A:A", 24)
    rs.set_column("B:D", 16)
    rs.set_row(0, 30)
    rs.write("A1", "Contagem de estoque de fim de ano", titulo)
    rs.write("A2", "Data da contagem", f(bold=True))
    rs.write_datetime("B2", datetime.datetime.combine(DATA, datetime.time()), data)
    rs.write_row("A4", ["Setor", "Produtos", "Já contados", "Faltam contar"], cab)
    fim = 4 + len(SETORES)
    for i, s in enumerate(SETORES):
        r, n = 5 + i, len(itens(s))
        ult = PRIMEIRA + n + len(SETORES[s]) + EXTRAS_EXCEL  # produtos, categorias e linhas livres
        a, c = (f"'{s}'!${x}${PRIMEIRA}:${x}${ult}" for x in "AB")
        rs.set_row(r - 1, 24)
        rs.write_url(r - 1, 0, f"internal:'{s}'!A1", link, s)
        rs.write_formula(r - 1, 1, f"=COUNTA({a})-{len(SETORES[s]) + 1}", inteiro, n)  # tira os títulos
        rs.write_formula(r - 1, 2, f'=COUNTIFS({a},"<>",{c},"<>")', inteiro, 0)
        rs.write_formula(r - 1, 3, f"=B{r}-C{r}", inteiro, n)
    rs.set_row(fim, 26)
    rs.write(fim, 0, "Total", tot)
    total = sum(len(itens(s)) for s in SETORES)
    for c, v in (("B", total), ("C", 0), ("D", total)):
        rs.write_formula(f"{c}{fim + 1}", f"=SUM({c}5:{c}{fim})", tot_n, v)
    rs.conditional_format(f"D5:D{fim}", {"type": "cell", "criteria": ">", "value": 0, "format": alerta})
    rs.merge_range(fim + 2, 0, fim + 2, 3, COMO, f(text_wrap=True))
    rs.set_row(fim + 2, 52)
    rs.set_paper(9)
    rs.fit_to_pages(1, 1)

    for s, ws in abas.items():
        ws.hide_gridlines(2)
        ws.set_column("A:A", 42)
        ws.set_column("B:C", 15)
        ws.set_row(0, 30)
        ws.write("A1", s, titulo)
        ws.write_url("C1", "internal:Resumo!A1", f(font_color="#" + AZUL, underline=1), "Voltar")
        ws.write("A2", "Contado por:", f(bold=True, align="right"))
        ws.merge_range("B2:C2", "", txt_dig)
        ws.write_row(PRIMEIRA - 2, 0, ["Produto", "Total", "kg ou un"], cab)
        r = PRIMEIRA - 1

        def categoria(nome):
            ws.merge_range(r, 0, r, 2, nome, faixa)
            ws.set_row(r, 20)

        atual = None
        for cat, prod, u in itens(s):
            if cat != atual:
                categoria(cat)
                atual, r = cat, r + 1
            ws.write(r, 0, prod, txt)
            ws.write_blank(r, 1, None, num)
            ws.write(r, 2, u, un)
            ws.set_row(r, 22)
            r += 1
        categoria("Outros produtos")
        for r in range(r + 1, r + 1 + EXTRAS_EXCEL):
            for c, fmt in enumerate((txt_dig, num, un)):
                ws.write_blank(r, c, None, fmt)
            ws.set_row(r, 22)
        ws.data_validation(PRIMEIRA - 1, 1, r, 1, {"validate": "decimal", "criteria": ">=", "value": 0,
                           "error_title": "Valor inválido", "error_message": "Digite só o número. Ex.: 2,5"})
        ws.data_validation(PRIMEIRA - 1, 2, r, 2, {"validate": "list", "source": UNIDADES,
                           "error_title": "Unidade", "error_message": "Escolha kg ou un."})
        ws.freeze_panes(PRIMEIRA - 1, 0)
        ws.set_paper(9)
        ws.set_margins(0.5, 0.5, 0.5, 0.6)
        ws.fit_to_pages(1, 0)
        ws.repeat_rows(PRIMEIRA - 2)
        ws.print_area(0, 0, r, 2)
        ws.set_footer(f"&L{s}&RPágina &P de &N")
    wb.close()


# ------------------------------- Word --------------------------------
def _el(pai, tag, **at):
    e = OxmlElement(tag)
    for k, v in at.items():
        e.set(qn("w:" + k), str(v))
    pai.append(e)
    return e


def por(c, t, tam=10.5, negrito=False, cor="000000", fundo=None, centro=False):
    par = c.paragraphs[0]
    par.alignment = AL.CENTER if centro else AL.LEFT
    par.paragraph_format.space_after = par.paragraph_format.space_before = Pt(0)
    run = par.add_run(t)
    run.font.size, run.bold = Pt(tam), negrito
    run.font.color.rgb = RGBColor.from_string(cor)
    if fundo:
        _el(c._tc.get_or_add_tcPr(), "w:shd", val="clear", color="auto", fill=fundo)
    c.vertical_alignment = VA.CENTER


def word(s, caminho):
    doc = Document()
    doc.styles["Normal"].font.name = "Arial"
    doc.styles["Normal"].font.size = Pt(10)
    doc.styles["Normal"].paragraph_format.space_after = Pt(3)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(1.3)
    sec.top_margin = sec.bottom_margin = Cm(1.3)
    sec.footer_distance = Cm(0.6)
    rod = sec.footer.paragraphs[0]
    rod.alignment = AL.CENTER
    rod.add_run(f"Ague Kazu · Contagem de estoque · {s} · Página ")
    for instr in ("PAGE", "NUMPAGES"):
        _el(rod._p, "w:fldSimple", instr=instr)
        if instr == "PAGE":
            rod.add_run(" de ")

    p = doc.add_paragraph()
    run = p.add_run(f"{s} · Contagem de estoque")
    run.bold, run.font.size, run.font.color.rgb = True, Pt(18), RGBColor.from_string(AZUL)
    doc.add_paragraph(f"Data: {DATA:%d/%m/%Y}        Contado por: ________________________________________")
    doc.add_paragraph(COMO).paragraph_format.space_after = Pt(6)

    larg = [10.4, 4.6, 3.4]
    t = doc.add_table(rows=0, cols=3)
    t.style = "Table Grid"
    t.autofit = False
    for g, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), larg):
        g.set(qn("w:w"), str(round(w * 567)))

    def linha(alt):
        lin = t.add_row()
        lin.height = Cm(alt)
        _el(lin._tr.get_or_add_trPr(), "w:cantSplit")
        for c, w in zip(lin.cells, larg):
            c.width = Cm(w)
        return lin

    def categoria(nome):
        lin = linha(0.6)
        c = lin.cells[0].merge(lin.cells[2])
        por(c, nome, 10.5, True, AZUL, CREME)
        c.paragraphs[0].paragraph_format.keep_with_next = True

    lin = linha(0.67)
    _el(lin._tr.get_or_add_trPr(), "w:tblHeader")
    for c, x in zip(lin.cells, ["Produto", "Total", "kg ou un"]):
        por(c, x, 10.5, True, "FFFFFF", AZUL, True)
    atual = None
    for cat, prod, u in itens(s):
        if cat != atual:
            categoria(cat)
            atual = cat
        cs = linha(0.67).cells
        por(cs[0], prod)
        por(cs[2], u, centro=True)
    categoria("Outros produtos")
    for _ in range(EXTRAS_WORD):
        por(linha(0.67).cells[2], "kg  /  un", cor="888888", centro=True)

    doc.save(caminho)


if __name__ == "__main__":
    for s in SETORES:
        nomes = [(c, p) for c, p, _ in itens(s)]
        produtos = [p for _, p in nomes]
        if len(set(produtos)) != len(produtos) or any(u not in UNIDADES for *_, u in itens(s)):
            sys.exit(f"Produto repetido ou unidade desconhecida em {s}")
    pasta = SAIDA / "folhas-para-imprimir"
    pasta.mkdir(parents=True, exist_ok=True)
    excel(SAIDA / "contagem-estoque-2026-12.xlsx")
    for s in SETORES:
        word(s, pasta / f"contagem-{sem_acento(s)}.docx")
        print(s, len(itens(s)), "produtos")
