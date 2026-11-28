"""Gera o Word da escala para impressão: A4 deitado, um setor por página (12 páginas).

Só calendários, nomes, horários, legenda e totais. As regras ficam no Excel.
"""

import datetime as dt

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from exportar_excel import COR, MESES, NOMES_DIA, OBS_DATA, ORDEM_ABAS, RESTAURANTE
from modelo import DIAS
from siglas import SIGLAS, TRABALHO

COR_SIGLA = {s[0]: s[5] for s in SIGLAS}


def sombrear(celula, cor):
    tcPr = celula._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), cor)
    tcPr.append(shd)


def margens_celula(tabela, cm=0.04):
    tblPr = tabela._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for lado in ("top", "bottom", "left", "right"):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:w"), str(int(cm * 567)) if lado in ("left", "right") else "0")
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def escrever(celula, texto, tam=7.5, negrito=False, cor=None, centro=True):
    celula.text = ""
    par = celula.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER if centro else WD_ALIGN_PARAGRAPH.LEFT
    pf = par.paragraph_format
    pf.space_before = pf.space_after = Pt(0)
    pf.line_spacing = 1.0
    run = par.add_run(str(texto))
    run.font.size = Pt(tam)
    run.font.bold = negrito
    if cor:
        run.font.color.rgb = RGBColor.from_string(cor)
    celula.vertical_alignment = 1  # centro


def paragrafo(container, texto, tam=9, negrito=False, cor=None, centro=False):
    par = container.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER if centro else WD_ALIGN_PARAGRAPH.LEFT
    par.paragraph_format.space_before = Pt(0)
    par.paragraph_format.space_after = Pt(1)
    run = par.add_run(texto)
    run.font.size = Pt(tam)
    run.font.bold = negrito
    if cor:
        run.font.color.rgb = RGBColor.from_string(cor)
    return par


def configurar_secao(sec):
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
    sec.left_margin = sec.right_margin = Cm(1.27)
    sec.top_margin = Cm(1.7)
    sec.bottom_margin = Cm(1.5)
    sec.header_distance = Cm(0.6)
    sec.footer_distance = Cm(0.4)


def cabecalho(sec, setor, mes):
    sec.header.is_linked_to_previous = False
    h = sec.header
    for p in list(h.paragraphs):
        p.text = ""
    par = h.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run(f"{RESTAURANTE.upper()} · ESCALA DE TRABALHO – {setor.upper()} · {MESES[mes][1]}")
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = RGBColor.from_string(COR["titulo"])


def rodape(sec):
    f = sec.footer
    par = f.paragraphs[0]
    par.text = ""
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    partes = [f"{s} = {desc.split(' (')[0]}" + (f" {h}" if h != "—" else "") for s, desc, h, *_ in SIGLAS]
    r = par.add_run("Legenda: " + " · ".join(partes))
    r.font.size = Pt(7)
    par2 = f.add_paragraph()
    par2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = par2.add_run(f"Domingo: todos no horário especial · Escala 5x2 · "
                      f"Atualizada em {dt.date.today():%d/%m/%Y}")
    r2.font.size = Pt(7)
    r2.font.italic = True
    for p in (par, par2):
        p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(0)


def calendario(doc, setor, mes, pessoas):
    _, _, dias = MESES[mes]
    lista = list(pessoas.keys())
    salao = setor == "Salão"
    extras = ["Almoço", "Jantar"] if salao else []
    ncol = 2 + len(lista) + len(extras)
    grupos = setor == "Cozinha"
    cab = 3 if grupos else 2
    nlin = cab + len(dias) + 2
    t = doc.add_table(rows=nlin, cols=ncol)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    margens_celula(t)

    larg_data, larg_dia = 1.4, 1.1
    disponivel = 27.0 - larg_data - larg_dia - 1.5 * len(extras)
    larg_p = min(4.5, disponivel / len(lista))
    larguras = [larg_data, larg_dia] + [larg_p] * len(lista) + [1.5] * len(extras)
    t.autofit = False
    tblPr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    for k, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(larguras[k] * 567)))
    for row in t.rows:
        for k, cel in enumerate(row.cells):
            cel.width = Cm(larguras[k])

    # Cabeçalho
    linha_nome = 1 if grupos else 0
    for k, txt in ((0, "Data"), (1, "Dia")):
        topo = t.cell(0, k)
        fim = t.cell(cab - 1, k)
        topo.merge(fim)
        escrever(topo, txt, 8, True)
        sombrear(topo, COR["cinza"])
    if grupos:
        manha = [p for p in lista if p.turno == "manha"]
        noite = [p for p in lista if p.turno == "noite"]
        a = t.cell(0, 2).merge(t.cell(0, 1 + len(manha)))
        escrever(a, "TURNO DA MANHÃ", 8, True)
        sombrear(a, COR["manha"])
        b = t.cell(0, 2 + len(manha)).merge(t.cell(0, 1 + len(lista)))
        escrever(b, "TURNO DA NOITE", 8, True)
        sombrear(b, COR["noite"])
    for k, p in enumerate(lista):
        c = 2 + k
        fundo = (COR["manha"] if p.turno == "manha" else COR["noite"]) if grupos else COR["cinza"]
        escrever(t.cell(linha_nome, c), p.nome, 8.5, True)
        sombrear(t.cell(linha_nome, c), fundo)
        escrever(t.cell(linha_nome + 1, c), p.horario, 6.5)
        sombrear(t.cell(linha_nome + 1, c), fundo)
    for k, txt in enumerate(extras):
        c = 2 + len(lista) + k
        topo = t.cell(0, c).merge(t.cell(cab - 1, c))
        escrever(topo, txt, 7, True)
        sombrear(topo, COR["cinza"])

    # Dias
    sal = [p for p in lista if p.turno == "salao"]
    for k, i in enumerate(dias):
        r = cab + k
        dom = DIAS[i].weekday() == 6
        fundo = COR["rosa"] if dom else COR["cinza"]
        escrever(t.cell(r, 0), DIAS[i].strftime("%d/%m"), 7.5, True)
        escrever(t.cell(r, 1), NOMES_DIA[DIAS[i].weekday()], 7.5, True)
        sombrear(t.cell(r, 0), fundo)
        sombrear(t.cell(r, 1), fundo)
        for j, p in enumerate(lista):
            sig = pessoas[p][i]
            cel = t.cell(r, 2 + j)
            escrever(cel, sig, 8, sig in ("F", "D", "FE"))
            if COR_SIGLA.get(sig, "FFFFFF") != "FFFFFF":
                sombrear(cel, COR_SIGLA[sig])
        if salao:
            fechado = OBS_DATA.get(DIAS[i], "").startswith(("Fechado", "Folga coletiva"))
            jan = sum(1 for p in sal if pessoas[p][i] in TRABALHO)
            ju = next(p for p in lista if p.nome == "Juliana")
            alm = jan + (1 if pessoas[ju][i] in TRABALHO else 0)
            for j, v in enumerate((alm, jan)):
                cel = t.cell(r, 2 + len(lista) + j)
                escrever(cel, "—" if fechado else v, 7.5, True)
                if not fechado and v < 5:
                    sombrear(cel, COR["alerta"])

    # Totais
    for k, (rot, sig) in enumerate((("Total de folgas", "F"), ("Total de dobras", "D"))):
        r = cab + len(dias) + k
        c0 = t.cell(r, 0).merge(t.cell(r, 1))
        escrever(c0, rot, 7, True)
        sombrear(c0, COR["cinza"])
        for j, p in enumerate(lista):
            n = sum(1 for i in dias if pessoas[p][i] == sig)
            cel = t.cell(r, 2 + j)
            escrever(cel, n, 8, True)
            sombrear(cel, COR["cinza_claro"])
        for j in range(len(extras)):
            sombrear(t.cell(r, 2 + len(lista) + j), COR["cinza_claro"])

    altura = Cm(0.40 if len(dias) > 31 else 0.41)
    for k, row in enumerate(t.rows):
        row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
        row.height = Cm(0.5) if k < cab and not (grupos and k == 0) else altura
    # Repetir cabeçalho se quebrar página
    for k in range(cab):
        trPr = t.rows[k]._tr.get_or_add_trPr()
        el = OxmlElement("w:tblHeader")
        el.set(qn("w:val"), "true")
        trPr.append(el)
    return t


def gerar_word(caminho, siglas):
    doc = Document()
    estilo = doc.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(8)
    primeira = True
    for mes in ("Dez", "Jan"):
        for setor in ORDEM_ABAS:
            if primeira:
                sec = doc.sections[0]
                configurar_secao(sec)
                rodape(sec)  # as demais seções herdam o rodapé
                primeira = False
            else:
                sec = doc.add_section(WD_SECTION.NEW_PAGE)
                configurar_secao(sec)
            cabecalho(sec, setor, mes)
            calendario(doc, setor, mes, siglas[setor])
    # parágrafos de quebra de seção bem pequenos, para não criar página em branco
    for par in doc.paragraphs:
        if par._p.pPr is not None and par._p.pPr.find(qn("w:sectPr")) is not None:
            par.paragraph_format.space_before = par.paragraph_format.space_after = Pt(0)
            rpr = OxmlElement("w:rPr")
            sz = OxmlElement("w:sz")
            sz.set(qn("w:val"), "2")
            rpr.append(sz)
            par._p.pPr.append(rpr)
            par.paragraph_format.line_spacing = Pt(1)
    # remove o parágrafo vazio inicial do documento, se houver
    corpo = doc.element.body
    primeiro = corpo[0]
    if primeiro.tag == qn("w:p") and not primeiro.xpath(".//w:t"):
        corpo.remove(primeiro)
    doc.save(caminho)
