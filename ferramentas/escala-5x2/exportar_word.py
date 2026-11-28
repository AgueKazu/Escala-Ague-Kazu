"""Gera o Word para impressão: A4 paisagem, um setor por página (12 páginas)."""

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from exportar_excel import COR, MESES
from modelo import COLETIVA, DATA_ATUALIZACAO, DIAS, FECHADO, HORARIOS, RESTAURANTE, SIGLA_DIA

COR_CODIGO = {"F": COR["F"], "FE": COR["FE"], "D": COR["D"], "DOM": COR["DOM"], "CM": COR["C"], "CN": COR["C"]}
ALTURA_LINHA = Cm(0.43)


def sombrear(cel, cor):
    tcPr = cel._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), cor)
    tcPr.append(shd)


def margens_celula(tabela, cm=0.05):
    tblPr = tabela._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for lado in ("top", "bottom", "left", "right"):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:w"), str(int(cm * 567)))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def altura(linha, h=ALTURA_LINHA):
    trPr = linha._tr.get_or_add_trPr()
    el = OxmlElement("w:trHeight")
    el.set(qn("w:val"), str(int(h.twips if hasattr(h, "twips") else h)))
    el.set(qn("w:hRule"), "exact")
    trPr.append(el)


def escrever(cel, texto, negrito=False, tam=7, cor=None, alin=WD_ALIGN_PARAGRAPH.CENTER, fonte_cor=None):
    cel.text = ""
    p = cel.paragraphs[0]
    p.alignment = alin
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run(str(texto))
    run.bold = negrito
    run.font.size = Pt(tam)
    if fonte_cor:
        run.font.color.rgb = RGBColor.from_string(fonte_cor)
    if cor:
        sombrear(cel, cor)
    cel.vertical_alignment = 1  # centro


def bordas(tabela):
    tblPr = tabela._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "8C8C8C")
        b.append(el)
    tblPr.append(b)


def largura_fixa(tabela, larguras_cm):
    """Larguras fixas (o LibreOffice usa a grade da tabela, não a largura das células)."""
    tblPr = tabela._tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)
    tw = tblPr.find(qn("w:tblW"))
    if tw is None:
        tw = OxmlElement("w:tblW")
        tblPr.append(tw)
    tw.set(qn("w:w"), str(int(sum(larguras_cm) * 567)))
    tw.set(qn("w:type"), "dxa")
    grade = tabela._tbl.tblGrid
    for col, w in zip(grade.findall(qn("w:gridCol")), larguras_cm):
        col.set(qn("w:w"), str(int(w * 567)))


def configurar(secao):
    secao.orientation = WD_ORIENT.LANDSCAPE
    secao.page_width, secao.page_height = Cm(29.7), Cm(21.0)
    secao.left_margin = secao.right_margin = Cm(1.27)
    secao.top_margin = Cm(1.55)
    secao.bottom_margin = Cm(1.45)
    secao.header_distance = Cm(0.5)
    secao.footer_distance = Cm(0.4)


def cabecalho_rodape(secao, setor, mes, simples=False):
    secao.header.is_linked_to_previous = False
    secao.footer.is_linked_to_previous = False
    h = secao.header.paragraphs[0]
    h.text = ""
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = h.add_run(f"{RESTAURANTE.upper()} · ESCALA DE TRABALHO – {setor.upper()} · {MESES[mes][0]}")
    r.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = RGBColor.from_string(COR["titulo"])
    f = secao.footer.paragraphs[0]
    f.text = ""
    f.alignment = WD_ALIGN_PARAGRAPH.CENTER
    leg = " · ".join(f"{h.sigla} {h.inicio}–{h.fim}" for h in HORARIOS)
    r = f.add_run(f"{leg} · F folga · FE restaurante fechado")
    r.font.size = Pt(7)
    if simples:  # versão de impressão: só a legenda das siglas
        return
    f2 = secao.footer.add_paragraph()
    f2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cores = "Cores: vermelho = folga · verde = fechado · laranja = dobra · rosa = domingo · azul = cobertura de turno"
    r = f2.add_run(f"{cores} · Escala atualizada em {DATA_ATUALIZACAO:%d/%m/%Y}")
    r.font.size = Pt(6.5)
    r.italic = True


def pagina(doc, setor, mes, pessoas, codigos, primeira, simples=False):
    secao = doc.sections[0] if primeira else doc.add_section(WD_SECTION.NEW_PAGE)
    configurar(secao)
    cabecalho_rodape(secao, setor, mes, simples)
    dias = MESES[mes][2]
    hor = {h.sigla: h for h in HORARIOS}
    cozinha = setor == "Cozinha"
    n_cab = 3 if cozinha else 2
    n_linhas = n_cab + len(dias) + 2
    n_col = 2 + len(pessoas)
    t = doc.add_table(rows=n_linhas, cols=n_col)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    bordas(t)
    margens_celula(t)
    largura_total = 27.0
    l_data, l_dia = 1.5, 1.2
    l_pessoa = min(3.2, (largura_total - l_data - l_dia) / len(pessoas))
    larguras = [l_data, l_dia] + [l_pessoa] * len(pessoas)
    largura_fixa(t, larguras)
    for row in t.rows:
        for c, w in enumerate(larguras):
            row.cells[c].width = Cm(w)
        altura(row)

    lin = 0
    if cozinha:
        manha = [k for k, p in enumerate(pessoas) if p.papel == "manha"]
        noite = [k for k, p in enumerate(pessoas) if p.papel == "noite"]
        for grupo, rot, cor in ((manha, "MANHÃ", COR["manha"]), (noite, "NOITE", COR["noite"])):
            a = t.cell(0, 2 + grupo[0]).merge(t.cell(0, 2 + grupo[-1]))
            escrever(a, rot, True, 7.5, cor)
        a = t.cell(0, 0).merge(t.cell(0, 1))
        escrever(a, "", cor=COR["cinza"])
        lin = 1
    escrever(t.cell(lin, 0), "Data", True, 7.5, COR["cinza"])
    escrever(t.cell(lin, 1), "Dia", True, 7.5, COR["cinza"])
    escrever(t.cell(lin + 1, 0), "", cor=COR["cinza"])
    escrever(t.cell(lin + 1, 1), "", cor=COR["cinza"])
    for k, p in enumerate(pessoas):
        cor = COR["manha"] if cozinha and p.papel == "manha" else (COR["noite"] if cozinha else COR["cinza"])
        escrever(t.cell(lin, 2 + k), p.nome, True, 7.5, cor)
        h = hor[p.sigla]
        escrever(t.cell(lin + 1, 2 + k), f"{h.sigla} {h.inicio}–{h.fim}", False, 6, cor)
    lin += 2

    for i in dias:
        cor_dia = COR["cinza"]
        if DIAS[i].weekday() == 6:
            cor_dia = COR["DOM"]
        if i in FECHADO:
            cor_dia = COR["FE"]
        elif i in COLETIVA and DIAS[i].weekday() != 6:
            cor_dia = COR["F"]
        escrever(t.cell(lin, 0), f"{DIAS[i]:%d/%m}", True, 7, cor_dia)
        escrever(t.cell(lin, 1), SIGLA_DIA[DIAS[i].weekday()], True, 7, cor_dia)
        for k, p in enumerate(pessoas):
            c = codigos[p][i]
            escrever(t.cell(lin, 2 + k), c, c in ("F", "D"), 8 if simples else 7, COR_CODIGO.get(c))
        lin += 1
    for rot, sig in (("Total de folgas", "F"), ("Total de dobras", "D")):
        a = t.cell(lin, 0).merge(t.cell(lin, 1))
        escrever(a, rot, True, 6.5, COR["cinza"])
        for k, p in enumerate(pessoas):
            n = sum(codigos[p][i] == sig for i in dias)
            escrever(t.cell(lin, 2 + k), n, True, 7.5, COR["cinza"])
        lin += 1


def gerar_word(caminho, escala, setores, ocultar=(), simples=False):
    """ocultar: nomes no formato "Setor:Nome" que não aparecem; simples: sem textos extras."""
    doc = Document()
    estilo = doc.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(7)
    estilo.paragraph_format.space_after = Pt(0)
    primeira = True
    for mes in (12, 1):
        for setor, pessoas in setores:
            visiveis = [p for p in pessoas if p.chave not in ocultar]
            pagina(doc, setor, mes, visiveis, escala[setor], primeira, simples)
            primeira = False
    # remove o parágrafo vazio inicial do documento
    corpo = doc.element.body
    primeiro = corpo[0]
    if primeiro.tag == qn("w:p") and not primeiro.xpath(".//w:t"):
        corpo.remove(primeiro)
    doc.core_properties.title = f"Escala 5x2 {RESTAURANTE} – dez/2026 e jan/2027"
    doc.save(caminho)
