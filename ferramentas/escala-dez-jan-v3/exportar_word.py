"""Monta o Word (A4 deitado): descrição do setor e, embaixo, a tabela de cada mês."""

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as VA, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from conferencia import cobertura_cozinha
from exportar_excel import CORES, MESES, cor_dia
from modelo import FERIADOS, GERAIS, NOMES_DIA, dom
from textos import LEGENDA, blocos, cab_pessoas, nota_contagem, rotulos_contagem, tabela_pessoas, titulo


def _el(pai, tag, **at):
    e = OxmlElement(tag)
    for k, v in at.items():
        e.set(qn("w:" + k), str(v))
    pai.append(e)
    return e


def por(c, txt, tam, negrito=False, cor=None, fundo=None, esq=False):
    par = c.paragraphs[0]
    par.alignment = AL.LEFT if esq else AL.CENTER
    par.paragraph_format.space_after = par.paragraph_format.space_before = Pt(0)
    for i, t in enumerate(str(txt).split("\n")):
        run = par.add_run(t)
        run.font.size, run.bold = Pt(tam), negrito
        run.font.color.rgb = RGBColor.from_string(cor or "000000")
        if i == 0 and "\n" in str(txt):
            run.add_break()
    if fundo:
        _el(c._tc.get_or_add_tcPr(), "w:shd", val="clear", color="auto", fill=CORES[fundo])
    c.vertical_alignment = VA.CENTER


def tabela(doc, linhas, larguras, margem):
    t = doc.add_table(rows=linhas, cols=len(larguras))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    mar = OxmlElement("w:tblCellMar")
    for lado in ("top", "left", "bottom", "right"):
        _el(mar, "w:" + lado, w=margem if lado in ("left", "right") else 10, type="dxa")
    look = t._tbl.tblPr.find(qn("w:tblLook"))
    look.addprevious(mar)
    for g, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), larguras):
        g.set(qn("w:w"), str(round(w * 567)))
    for lin in t.rows:
        _el(lin._tr.get_or_add_trPr(), "w:cantSplit")
        for c, w in zip(lin.cells, larguras):
            c.width = Cm(w)
    return t


def repetir(lin):
    _el(lin._tr.get_or_add_trPr(), "w:tblHeader")


def legenda(doc):
    t = tabela(doc, 1, [4.55] * 6, 40)
    for c, (cor, txt) in zip(t.rows[0].cells, LEGENDA):
        por(c, txt, 9, True, "FFFFFF" if cor == "F" else None, cor)


def contagem(s, e, x, k):
    if x in GERAIS or x in FERIADOS:
        return "–"
    if s.nome == "Cozinha" and not dom(x):
        return cobertura_cozinha(e, x)[k]
    return sum(e[n][x] != "F" for n in e if not (s.nome == "Salão" and n == "Juliana" and not dom(x)))


def secao(doc, s, e, atencao, primeira, meses):
    h = doc.add_heading(f"{s.nome} · Escala 5x2 · {titulo(meses)}", 1)
    h.paragraph_format.page_break_before = not primeira
    legenda(doc)
    for tit, linhas in blocos(s, atencao, meses):
        doc.add_heading(tit, 2)
        for t in linhas:
            doc.add_paragraph(t, style="List Bullet")
    h = doc.add_heading("Folgas e dobras de cada pessoa", 2)
    h.paragraph_format.page_break_before = len(s.pessoas) <= 6 and len(atencao) < 2  # setor pequeno: lista e quadros juntos
    dados = [cab_pessoas(meses)] + tabela_pessoas(s, e, meses)
    t = tabela(doc, len(dados), [2.4, 2.7, 3.9, 4.3, 4.6, 4.8, 5.0] if len(meses) == 2 else [2.8, 3.0, 7.0, 7.4, 7.5], 60)
    repetir(t.rows[0])
    for i, (lin, vals) in enumerate(zip(t.rows, dados)):
        for j, (c, v) in enumerate(zip(lin.cells, vals)):
            por(c, v, 9, i == 0 or j == 0, None, "data" if i == 0 else None, i > 0)
            c.paragraphs[0].paragraph_format.keep_with_next = i < len(dados) - 1  # tabela inteira na mesma página

    for k_mes, (nome_mes, mes) in enumerate(meses):
        h = doc.add_heading(f"{s.nome} · {nome_mes}", 2)
        h.paragraph_format.page_break_before = len(s.pessoas) > 6
        rot = rotulos_contagem(s)
        t = tabela(doc, 2 + len(s.pessoas) + len(rot), [1.85, 1.95] + ([0.7] * 31 + [1.0, 1.05] if s.totais else [0.76] * 31), 8)
        a, b = t.rows[0], t.rows[1]
        repetir(a)
        repetir(b)
        ca, cb = a.cells, b.cells
        for c, txt in ((0, "Funcionário"), (1, "Horário"), (33, "Folgas"), (34, "Dobras"))[:4 if s.totais else 2]:
            por(ca[c].merge(cb[c]), txt, 7 if c < 2 else 6.5, True, None, "data")
        for i, x in enumerate(mes):
            por(ca[2 + i], f"{x:%d/%m}", 6, True, None, "data")
            por(cb[2 + i], NOMES_DIA[x.weekday()], 6.5, True, None, "DOM" if dom(x) else "data")
        for q, p in enumerate(s.pessoas):
            cs = t.rows[2 + q].cells
            t.rows[2 + q].height = Cm(0.72)
            por(cs[0], p.nome, 8, True, esq=True)
            por(cs[1], f"{p.horario[0]}–{p.horario[1]}", 7)
            for i, x in enumerate(mes):
                cor = cor_dia(e[p.nome][x], x)
                por(cs[2 + i], "", 6, fundo=None if cor == "T" else cor)
            if not s.totais:
                continue
            por(cs[33], sum(e[p.nome][x] == "F" for x in mes), 9, True, None, "total")
            por(cs[34], sum(e[p.nome][x] == "B" for x in mes), 9, True, None, "total")
        for k, nome in enumerate(rot):
            cs = t.rows[2 + len(s.pessoas) + k].cells
            por(cs[0].merge(cs[1]), nome, 7, True, None, "total", True)
            for i, x in enumerate(mes):
                por(cs[2 + i], contagem(s, e, x, k), 8, True, None, "total")
            for c, cod in ((33, "F"), (34, "B")) if s.totais else ():
                por(cs[c], sum(e[p.nome][x] == cod for p in s.pessoas for x in mes) if k == 0 else "", 8, True, None, "total")
        if nota_contagem(s, e):
            doc.add_paragraph(nota_contagem(s, e)).paragraph_format.space_before = Pt(4)


def novo_documento():
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Cm(29.7), Cm(21)
    sec.left_margin = sec.right_margin = Cm(0.9)
    sec.top_margin = sec.bottom_margin = Cm(1.1)
    for nome, tam, antes, depois in (("Normal", 10, 0, 2), ("List Bullet", 10, 0, 1), ("Heading 1", 17, 0, 6), ("Heading 2", 12, 8, 3)):
        st = doc.styles[nome]
        st.font.name, st.font.size = "Arial", Pt(tam)
        fontes = st.element.get_or_add_rPr().get_or_add_rFonts()
        for k in list(fontes.attrib):
            if "Theme" in k:
                del fontes.attrib[k]
        for k in ("ascii", "hAnsi", "cs", "eastAsia"):
            fontes.set(qn("w:" + k), "Arial")
        st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(antes), Pt(depois)
        if nome.startswith("Heading"):
            st.font.color.rgb = RGBColor.from_string(CORES["titulo"])
    return doc


def gerar_word(caminho, escala, atencao, setores, meses=MESES):
    doc = novo_documento()
    doc.core_properties.title = f"Escala 5x2 · {titulo(meses)}"
    doc.core_properties.author = "Ague Kazu"
    for i, s in enumerate(setores):
        secao(doc, s, escala[s.nome], atencao[s.nome], i == 0, meses)
    doc.save(caminho)


PAGINAS = [("Bar", "Sushi"), ("Salão",), ("Cozinha",), ("Pia", "Refeitório")]


def gerar_calendario(caminho, escala, setores, nome_mes, mes):
    """Só os quadros de cores, uma página para cada grupo de PAGINAS."""
    doc = novo_documento()
    doc.core_properties.title = f"Escala 5x2 · {nome_mes}"
    doc.core_properties.author = "Ague Kazu"
    por_nome = {s.nome: s for s in setores}
    for k, grupo in enumerate(PAGINAS):
        for j, nome in enumerate(grupo):
            s = por_nome[nome]
            h = doc.add_heading(f"{nome} · {nome_mes}", 1)
            h.paragraph_format.page_break_before = k > 0 and j == 0
            h.paragraph_format.space_before = Pt(24 if j else 0)
            t = tabela(doc, 2 + len(s.pessoas), [2.2, 2.0] + [0.76] * 31, 8)
            a, b = t.rows[0], t.rows[1]
            a.height = b.height = Cm(0.6)
            for c, txt in ((0, "Funcionário"), (1, "Horário")):
                por(a.cells[c].merge(b.cells[c]), txt, 8, True, None, "data")
            for i, x in enumerate(mes):
                por(a.cells[2 + i], f"{x:%d/%m}", 7, True, None, "data")
                por(b.cells[2 + i], NOMES_DIA[x.weekday()], 7.5, True, None, "DOM" if dom(x) else "data")
            for lin, p in zip(t.rows[2:], s.pessoas):
                lin.height = Cm(1.2)
                cs = lin.cells
                por(cs[0], p.nome, 10, True, esq=True)
                por(cs[1], f"{p.horario[0]}–{p.horario[1]}", 7.5)
                for i, x in enumerate(mes):
                    cor = cor_dia(escala[nome][p.nome][x], x)
                    por(cs[2 + i], "", 6, fundo=None if cor == "T" else cor)
    doc.save(caminho)
