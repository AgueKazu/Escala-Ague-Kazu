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
PRIMEIRA = 6  # primeira linha de produto nas abas

INSTRUCOES = [
    "Pare a entrada e a saída de mercadoria enquanto o setor estiver contando.",
    "Conte só o que está fisicamente no setor. O que está no Estoque é contado no Estoque.",
    "Use a unidade indicada. Se a sua for outra, troque a unidade antes de contar.",
    "Embalagem aberta entra como fração: meia garrafa = 0,5.",
    "Não tem o produto? Escreva 0. Em branco quer dizer que ainda falta contar.",
    "Uma pessoa conta e outra confere.",
    "O custo unitário é o da mesma unidade contada: contou em kg, use o preço por kg.",
    "Contou em pacote, caixa ou unidade? Preencha quantos kg tem cada um e o total em kg sai sozinho.",
]
LEGENDA = ("Unidades: un = unidade, cx = caixa, pct = pacote, gf = garrafa, lt = lata, sc = saco, "
           "fd = fardo, rl = rolo, bdj = bandeja, mç = maço.")


def sem_acento(t):
    return unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()


# ------------------------------- Excel -------------------------------
def excel(caminho):
    wb = xlsxwriter.Workbook(str(caminho))
    wb.set_calc_mode("auto")

    def f(**k):
        return wb.add_format({"font_name": "Arial", "font_size": 11, "valign": "vcenter", **k})

    b = {"border": 1, "border_color": "#A6A6A6"}
    dig = {**b, "bg_color": "#" + AMARELO}
    titulo = f(bold=True, font_size=16, font_color="#" + AZUL)
    cab = f(bold=True, font_color="white", bg_color="#" + AZUL, align="center", text_wrap=True, **b)
    txt, forte = f(text_wrap=True, **b), f(bold=True, **b)
    txt_dig = f(text_wrap=True, **dig)
    un, num = f(align="center", **dig), f(num_format="#,##0.###", align="center", **dig)
    din_dig = f(num_format='"R$" #,##0.00', **dig)
    din = f(num_format='"R$" #,##0.00', **b)
    data = f(num_format="dd/mm/yyyy", align="center", **dig)
    data_ro = f(num_format="dd/mm/yyyy", align="left")
    inteiro, pct = f(align="center", num_format="0", **b), f(align="center", num_format="0%", **b)
    tot = {"bold": True, "bg_color": "#" + CINZA, **b}
    t_txt, t_int = f(**tot), f(align="center", num_format="0", **tot)
    kg, t_kg = f(num_format="#,##0.00", **b), f(num_format="#,##0.00", **tot)
    t_pct, t_din = f(align="center", num_format="0%", **tot), f(num_format='"R$" #,##0.00', **tot)
    rot, solto = f(bold=True), f(text_wrap=True)
    vermelho = wb.add_format({"bg_color": "#F8C9C6", "font_color": "#B71C1C"})
    alerta = wb.add_format({"bg_color": "#FFD9A0"})

    rs = wb.add_worksheet("Resumo")
    abas = {s: wb.add_worksheet(s) for s in SETORES}

    # Resumo
    rs.hide_gridlines(2)
    rs.set_column("A:A", 20)
    rs.set_column("B:E", 13)
    rs.set_column("F:F", 14)
    rs.set_column("G:G", 18)
    rs.set_column("H:H", 12)
    rs.set_row(0, 30)
    rs.write("A1", "Ague Kazu · Contagem de estoque de fim de ano", titulo)
    rs.write("A2", "Data da contagem", rot)
    rs.write_datetime("B2", datetime.datetime.combine(DATA, datetime.time()), data)
    rs.write("C2", "  Mude aqui e a data muda em todas as abas.", f(font_color="#666666"))
    rs.set_row(3, 34)
    rs.write_row("A4", ["Setor", "Itens na lista", "Já contados", "Faltam contar", "Contados sem custo",
                        "Total em kg", "Valor em estoque", "% do total"], cab)
    for i, s in enumerate(SETORES):
        r, n = 5 + i, len(itens(s))
        ult = PRIMEIRA + n + EXTRAS_EXCEL - 1

        def col(c):
            return f"'{s}'!${c}${PRIMEIRA}:${c}${ult}"

        rs.set_row(r - 1, 24)
        rs.write_url(r - 1, 0, f"internal:'{s}'!A1", f(bold=True, font_color="#" + AZUL, underline=1, **b), s)
        rs.write_formula(r - 1, 1, f'=COUNTIFS({col("B")},"<>")', inteiro, n)
        rs.write_formula(r - 1, 2, f'=COUNTIFS({col("B")},"<>",{col("D")},"<>")', inteiro, 0)
        rs.write_formula(r - 1, 3, f"=B{r}-C{r}", inteiro, n)
        rs.write_formula(r - 1, 4, f'=COUNTIFS({col("B")},"<>",{col("D")},">0",{col("G")},"")', inteiro, 0)
        rs.write_formula(r - 1, 5, f'=SUM({col("F")})', kg, 0)
        rs.write_formula(r - 1, 6, f'=SUM({col("H")})', din, 0)
        rs.write_formula(r - 1, 7, f"=IF($G$10=0,0,G{r}/$G$10)", pct, 0)
    total = sum(len(itens(s)) for s in SETORES)
    rs.set_row(9, 26)
    rs.write("A10", "Total da casa", t_txt)
    for c, fmt, v in (("B", t_int, total), ("C", t_int, 0), ("D", t_int, total), ("E", t_int, 0), ("F", t_kg, 0),
                      ("G", t_din, 0)):
        rs.write_formula(f"{c}10", f"=SUM({c}5:{c}9)", fmt, v)
    rs.write_formula("H10", "=SUM(H5:H9)", t_pct, 0)
    rs.conditional_format("D5:E9", {"type": "cell", "criteria": ">", "value": 0, "format": alerta})
    rs.write("A12", "Como contar", f(bold=True, font_size=13, font_color="#" + AZUL))
    for i, t in enumerate(INSTRUCOES):
        rs.merge_range(12 + i, 0, 12 + i, 7, f"{i + 1}. {t}", solto)
        rs.set_row(12 + i, 20)
    linha = 13 + len(INSTRUCOES)
    rs.merge_range(linha, 0, linha, 7, "Células amarelas são para preencher. Em laranja, o que ainda falta. "
                   "Em vermelho, produto vencido na data da contagem.", solto)
    rs.set_row(linha, 34)
    rs.merge_range(linha + 1, 0, linha + 1, 7, LEGENDA, solto)
    rs.set_row(linha + 1, 34)
    rs.set_landscape()
    rs.set_paper(9)
    rs.fit_to_pages(1, 1)

    # Setores
    for s, ws in abas.items():
        lista = itens(s)
        n = len(lista) + EXTRAS_EXCEL
        ult = PRIMEIRA + n - 1
        ws.hide_gridlines(2)
        for c, w in zip("ABCDEFGHIJ", (37, 33, 10, 13, 13, 13, 15, 16, 14, 26)):
            ws.set_column(f"{c}:{c}", w)
        ws.set_row(0, 30)
        ws.write("A1", f"{s} · Contagem de estoque", titulo)
        ws.write("A2", "Data da contagem", rot)
        ws.write_formula("B2", "=Resumo!$B$2", data_ro, (DATA - datetime.date(1899, 12, 30)).days)
        ws.write("A3", "Contado por", rot)
        ws.write_blank("B3", None, txt_dig)
        ws.write("D3", "Conferido por", rot)
        ws.merge_range("E3:G3", "", txt_dig)
        ws.write("D2", "Valor do setor", rot)
        ws.merge_range("E2:G2", "", t_din)
        ws.write_formula("E2", f"=SUM(H{PRIMEIRA}:H{ult})", t_din, 0)
        ws.write_url("J1", "internal:Resumo!A1", f(font_color="#" + AZUL, underline=1), "Voltar ao resumo")
        ws.set_row(4, 32)
        ws.write_row(PRIMEIRA - 2, 0, ["Categoria", "Produto", "Unidade", "Quantidade contada", "Kg de cada unidade",
                                       "Total em kg", "Custo unitário",
                                       "Valor total", "Validade", "Observação"], cab)
        for i in range(n):
            r = PRIMEIRA - 1 + i
            ws.set_row(r, 21)
            if i < len(lista):
                cat, prod, u = lista[i]
                ws.write(r, 0, cat, txt)
                ws.write(r, 1, prod, forte)
                ws.write(r, 2, u, un)
            else:
                for c, fmt in enumerate((txt_dig, txt_dig, un)):
                    ws.write_blank(r, c, None, fmt)
            ws.write_blank(r, 3, None, num)
            x = r + 1
            if i < len(lista) and u in ("kg", "g"):  # já é peso: não precisa informar
                ws.write_blank(r, 4, None, txt)
            else:
                ws.write_blank(r, 4, None, num)
            ws.write_formula(r, 5, f'=IF(D{x}="","",IF(C{x}="kg",D{x},IF(C{x}="g",D{x}/1000,IF(E{x}="","",D{x}*E{x}))))',
                             kg, "")
            ws.write_blank(r, 6, None, din_dig)
            ws.write_formula(r, 7, f'=IF(OR(D{x}="",G{x}=""),"",D{x}*G{x})', din, "")
            ws.write_blank(r, 8, None, data)
            ws.write_blank(r, 9, None, txt_dig)
        p = PRIMEIRA
        ws.data_validation(f"C{p}:C{ult}", {"validate": "list", "source": UNIDADES, "error_type": "warning",
                                          "error_title": "Unidade fora da lista", "error_message": "Quer usar mesmo assim?"})
        for c, nome in (("D", "a quantidade"), ("E", "o peso em kg"), ("G", "o custo")):
            ws.data_validation(f"{c}{p}:{c}{ult}", {"validate": "decimal", "criteria": ">=", "value": 0,
                               "error_title": "Valor inválido", "error_message": f"Digite {nome} só com números. Ex.: 2,5"})
        ws.data_validation(f"I{p}:I{ult}", {"validate": "date", "criteria": ">=", "value": datetime.date(2020, 1, 1),
                                          "error_title": "Data inválida", "error_message": "Digite a data assim: 15/01/2027"})
        ws.conditional_format(f"I{p}:I{ult}", {"type": "formula", "format": vermelho,
                              "criteria": f'=AND($I{p}<>"",$I{p}<$B$2,$D{p}<>0)'})
        ws.conditional_format(f"G{p}:G{ult}", {"type": "formula", "format": alerta,
                              "criteria": f'=AND($B{p}<>"",$D{p}>0,$G{p}="")'})
        ws.autofilter(PRIMEIRA - 2, 0, ult - 1, 9)
        ws.freeze_panes(PRIMEIRA - 1, 2)
        ws.set_landscape()
        ws.set_paper(9)
        ws.set_margins(0.4, 0.4, 0.5, 0.6)
        ws.fit_to_pages(1, 0)
        ws.repeat_rows(PRIMEIRA - 2)
        ws.print_area(0, 0, ult - 1, 9)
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
    doc.add_paragraph(f"Data: {DATA:%d/%m/%Y}        Início: ____:____        Fim: ____:____")
    for quem in ("Contado por", "Conferido por"):
        p = doc.add_paragraph(f"{quem}: ______________________________    Assinatura: ______________________________")
        p.paragraph_format.space_before = Pt(8)
    doc.add_paragraph("Conte só o que está neste setor. Embalagem aberta entra como fração (meia garrafa = 0,5). "
                      "Se não tiver o produto, escreva 0. Se a unidade for outra, risque e corrija. "
                      "Kg de cada: contou em pacote, caixa ou unidade? Anote quantos kg tem cada um.")
    doc.add_paragraph(LEGENDA).paragraph_format.space_after = Pt(6)

    larg = [5.7, 2.1, 2.7, 2.6, 2.4, 2.9]
    t = doc.add_table(rows=0, cols=6)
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
        c = lin.cells[0].merge(lin.cells[5])
        por(c, nome, 10.5, True, AZUL, CREME)
        c.paragraphs[0].paragraph_format.keep_with_next = True

    lin = linha(0.67)
    _el(lin._tr.get_or_add_trPr(), "w:tblHeader")
    for c, x in zip(lin.cells, ["Produto", "Unidade", "Quantidade", "Kg de cada", "Validade", "Observação"]):
        por(c, x, 10.5, True, "FFFFFF", AZUL, True)
    atual = None
    for cat, prod, u in itens(s):
        if cat != atual:
            categoria(cat)
            atual = cat
        cs = linha(0.67).cells
        por(cs[0], prod)
        por(cs[1], u, centro=True)
        if u in ("kg", "g"):  # a quantidade já é o peso
            por(cs[3], "—", cor="888888", centro=True)
    categoria("Produtos que não estavam na lista")
    for _ in range(EXTRAS_WORD):
        linha(0.67)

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
