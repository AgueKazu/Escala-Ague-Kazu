"""Gera o Excel e o Word da escala de janeiro/2027."""

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from conferencia import contagens
from modelo import (ABERTOS, DIAS, DOMINGO, DOMINGOS, NOMES_DIA, REGRAS_GERAIS, SEMANAS, SETORES,
                    dia_semana)

TITULO = "Escala 5x2 · Janeiro/2027"
CORES = {
    "data": "D9D9D9",  # cinza: datas
    "F": "FF5B5B",  # vermelho: folga
    "X": "7CC97C",  # verde: feriado
    "B": "FFA640",  # laranja: dobra
    "DOM": "F9C6DD",  # rosa: domingo
    "T": "FFFFFF",
    "total": "EDEDED",
    "titulo": "1F3864",
}
LEGENDA = [
    ("data", "Datas (cinza)"),
    ("F", "FOLGA = folga semanal (vermelho)"),
    ("X", "FER = 01/01 feriado, restaurante fechado, não conta como folga (verde)"),
    ("B", "Dobra (laranja): horário dentro da célula, 2h de intervalo"),
    ("DOM", "Domingo (rosa): 10:30 às 19:54, 1h de intervalo"),
]


def celula(pessoa, cod, d):
    """Texto e cor de uma célula da escala."""
    if cod == "X":
        return "FER", "X"
    if cod == "F":
        return "FOLGA", "F"
    if cod == "B":
        return f"{pessoa.dobra[0]}\n{pessoa.dobra[1]}", "B"
    if dia_semana(d) == 6:
        return f"{DOMINGO[0]}\n{DOMINGO[1]}", "DOM"
    return f"{pessoa.horario[0]}\n{pessoa.horario[1]}", "T"


def totais(linha):
    return (sum(v == "F" for v in linha.values()),
            sum(v == "B" for v in linha.values()),
            sum(linha[d] == "F" for d in DOMINGOS))


def _dias(lista):
    return ", ".join(f"{d:02d}/01 ({NOMES_DIA[dia_semana(d)].lower()})" for d in lista) if lista else "nenhum"


def excecoes_do_setor(setor, exc):
    """Pontos de atenção que falam deste setor."""
    return [t for t in exc if f"({setor.nome})" in t or t.startswith(setor.nome + ":")]


def ok_do_setor(setor, ok):
    """Regras cumpridas que valem para este setor (tira as que falam só de outro setor)."""
    especificas = {"Salão": "Salão", "Cozinha": "Cozinha", "Joelma": "Refeitório", "Bar, Sushi e Pia": "Bar Sushi Pia"}
    saida = []
    for t in ok:
        dono = next((v for k, v in especificas.items() if t.startswith(k)), None)
        if dono is None or setor.nome in dono.split():
            saida.append(t)
    return saida


def descricao_setor(setor, escala, exc=()):
    """Linhas da descrição detalhada que vai acima da tabela: (texto, tipo)."""
    e = escala[setor.nome]
    linhas = [("Resumo do setor", None)]
    tem_dobra = any(p.dobra for p in setor.pessoas)
    total_f = sum(v == "F" for n in e for v in e[n].values())
    total_b = sum(v == "B" for n in e for v in e[n].values())
    pres = {d: sum(e[n][d] != "F" for n in e) for d in ABERTOS}
    menor = min(pres.values())
    linhas.append((f"{len(setor.pessoas)} funcionários: {', '.join(p.nome for p in setor.pessoas)}. "
                   f"Restaurante aberto em {len(ABERTOS)} dias de janeiro (fechado em 01/01 feriado, 02/01, 03/01 e 27/01 folga geral).", "item"))
    linhas.append((f"No mês: {total_f} folgas no total do setor (média de {total_f / len(setor.pessoas):.0f} por pessoa, "
                   f"contando 02/01, 03/01 e 27/01)" + (f" e {total_b} dobras" if tem_dobra else "") + ". "
                   f"Pessoas trabalhando por dia aberto: de {menor} a {max(pres.values())}"
                   + (f" (dias com {menor}: {_dias([d for d in ABERTOS if pres[d] == menor])})" if menor < len(setor.pessoas) else "")
                   + ".", "item"))

    linhas.append(("Horários de trabalho", None))
    grupos = {}
    for p in setor.pessoas:
        grupos.setdefault(p.horario, []).append(p.nome)
    nomes_turno = {"08:00": "Turno da manhã", "13:30": "Turno da noite", "11:30": "Turno do salão"}
    for h, nomes in grupos.items():
        linhas.append((f"{nomes_turno[h[0]]}: entrada {h[0]}, saída {h[1]}, {h[2]} de intervalo – {', '.join(nomes)}.", "item"))
    dobras = {}
    for p in setor.pessoas:
        if p.dobra:
            dobras.setdefault(p.dobra, []).append(p.nome)
    for h, nomes in dobras.items():
        txt = (f"Dia de dobra: entrada {h[0]}, saída {h[1]}, {h[2]} de intervalo – podem dobrar: {', '.join(nomes)}. "
               "A dobra aparece em laranja na tabela, com o horário dentro da célula.")
        if setor.nome == "Cozinha":
            txt += " (Horário da dobra da cozinha confirmado: 11:30 às 23:00, igual ao Sushi e à Pia.)"
        linhas.append((txt, "item"))
    if not tem_dobra:
        linhas.append(("Este setor não tem dobra.", "item"))
    linhas.append((f"Domingos (10, 17, 24 e 31/01): horário único das {DOMINGO[0]} às {DOMINGO[1]}, {DOMINGO[2]} de intervalo, "
                   "para todos que trabalham, sem dobra. Aparecem em rosa.", "item"))

    linhas.append(("Equipe e observações de cada pessoa", None))
    for p in setor.pessoas:
        partes = [f"{p.nome}: {nomes_turno[p.horario[0]].lower()} ({p.horario[0]}–{p.horario[1]})"]
        partes.append("mulher – 2 domingos de folga quinzenais (03 e 17/01)" if p.mulher and not p.folga_fim_de_semana
                      else "folga todo sábado e domingo" if p.folga_fim_de_semana
                      else "homem – 1 domingo de folga no mês (03/01)")
        partes.append(f"dobra {p.dobra[0]}–{p.dobra[1]}" if p.dobra else "não faz dobra")
        if p.observacao:
            partes.append(p.observacao)
        linhas.append((" · ".join(partes) + ".", "item"))

    linhas.append(("Regras do setor (como foram pedidas)", None))
    linhas += [(t, "item") for t in setor.regras]

    linhas.append(("Conferência deste setor", None))
    meus = excecoes_do_setor(setor, exc)
    if meus:
        linhas.append(("Tudo foi cumprido, exceto os pontos abaixo (não couberam junto com as outras regras):", "item"))
        linhas += [("⚠ " + t, "item") for t in meus]
        if setor.nome == "Salão":
            linhas.append(("Por que o salão não fecha 6 todos os dias: com 8 pessoas e 2 folgas cada, são 16 folgas por semana. "
                           "Como os homens trabalham todo domingo, as folgas caem de segunda a sábado e sobram cerca de 5,3 pessoas por dia. "
                           "Os dias com 5 ficam de preferência de segunda a quarta; no domingo 17/01 as 3 mulheres folgam juntas (regra quinzenal). "
                           "Com mais uma pessoa no salão, todos os dias passam a ter 6.", "item"))
        if setor.nome == "Cozinha":
            linhas.append(("Por que a cozinha não fecha 7 e 6 em todos os dias: quem é da manhã e dobra termina às 23:00 e só pode voltar "
                           "às 08:00 se tiver 11h de descanso, então a dobra da manhã só pode cair no sábado ou na véspera da própria folga. "
                           "Somando Rony, Jair e Edna sem dobra e Rafael sem dobra terça e quarta, faltam vagas de dobra em alguns dias.", "item"))
    else:
        linhas.append(("✔ Todas as regras deste setor e as regras gerais foram cumpridas.", "item"))

    linhas.append(("Resumo por funcionário", None))
    for p in setor.pessoas:
        lin = e[p.nome]
        folgas = [d for d in DIAS if lin[d] == "F"]
        dobras_p = [d for d in DIAS if lin[d] == "B"]
        dom_trab = [d for d in DOMINGOS if lin[d] != "F"]
        trab = sum(lin[d] in ("T", "B") for d in DIAS)
        por_semana = "; ".join(
            f"{sem[0]:02d}–{sem[-1]:02d}: " + ", ".join(f"{d:02d} ({NOMES_DIA[dia_semana(d)].lower()})"
                                                       + (" geral" if d == 27 else "")
                                                       for d in sem if lin[d] == "F")
            for sem in SEMANAS)
        seq, maior = 0, 0
        for d in range(4, 32):
            seq = 0 if lin[d] == "F" else seq + 1
            maior = max(maior, seq)
        txt = (f"{p.nome} ({p.horario[0]}–{p.horario[1]}): {trab} dias de trabalho, {len(folgas)} folgas"
               + (f", {len(dobras_p)} dobras" if p.dobra else "") +
               f", no máximo {maior} dias seguidos. "
               f"Folgas por semana – 28/12–03/01: 02 (sáb) e 03 (dom); {por_semana}. "
               + (f"Dobras: {_dias(dobras_p)} ({p.dobra[0]}–{p.dobra[1]}). " if p.dobra else "") +
               f"Domingos trabalhados: {', '.join(f'{d:02d}' for d in dom_trab) if dom_trab else 'nenhum'}.")
        linhas.append((txt, "item"))

    linhas.append(("Folgas e dobras dia a dia", None))
    linhas.append(("01/01 (sex): feriado, restaurante fechado (não conta como folga). "
                   "02/01 (sáb) e 03/01 (dom): folga de toda a equipe.", "item"))
    cont = dict(contagens(escala)[setor.nome])
    for d in range(4, 32):
        if d == 27:
            linhas.append(("27/01 (qua): folga geral de toda a equipe (conta como folga da semana).", "item"))
            continue
        fol = [p.nome for p in setor.pessoas if e[p.nome][d] == "F"]
        dob = [p.nome for p in setor.pessoas if e[p.nome][d] == "B"]
        partes = [f"{d:02d}/01 ({NOMES_DIA[dia_semana(d)].lower()}{', horário de domingo' if dia_semana(d) == 6 else ''})",
                  f"trabalham {len(setor.pessoas) - len(fol)}",
                  "folga: " + (", ".join(fol) if fol else "ninguém")]
        if tem_dobra and dia_semana(d) != 6:
            partes.append("dobra: " + (", ".join(dob) if dob else "ninguém"))
        if setor.nome == "Cozinha" and dia_semana(d) != 6:
            partes.append(f"manhã {cont['Manhã (meta 7)'][d]}/7, noite {cont['Noite (meta 6)'][d]}/6")
        linhas.append((" · ".join(partes) + ".", "item"))

    linhas.append(("Como ler a tabela", None))
    linhas.append(("Cada linha é um funcionário e cada coluna um dia de janeiro (data e dia da semana no cabeçalho cinza; domingos com o dia em rosa). "
                   "Dentro da célula está o horário de entrada e de saída do dia. FOLGA em vermelho, FER (feriado) em verde, "
                   "dobra em laranja com o horário da dobra, domingo trabalhado em rosa com o horário de domingo. "
                   "No fim de cada linha: total de folgas no mês (inclui 02/01, 03/01 e 27/01; o feriado não conta), total de dobras e domingos de folga. "
                   "Na última linha, quantas pessoas trabalham em cada dia.", "item"))
    linhas.append(("Regras gerais", None))
    linhas += [(t, "geral") for t in REGRAS_GERAIS]
    return linhas


def _alvo(setores):
    """Nome que vai no título: o setor, quando o arquivo é de um setor só."""
    return setores[0].nome if len(setores) == 1 else "todos os setores"


# ============================== EXCEL ==============================

def _fill(cor):
    return PatternFill("solid", start_color=CORES.get(cor, cor), end_color=CORES.get(cor, cor))


fino = Side(style="thin", color="A6A6A6")
BORDA = Border(left=fino, right=fino, top=fino, bottom=fino)
CENTRO = Alignment(horizontal="center", vertical="center", wrap_text=True)


def gerar_excel(caminho, escala, ok, exc, setores=None):
    setores = setores or SETORES
    alvo = _alvo(setores)
    if len(setores) == 1:
        ok, exc = ok_do_setor(setores[0], ok), excecoes_do_setor(setores[0], exc)
    wb = Workbook()
    ws = wb.active
    ws.title = "Resumo"
    ws.column_dimensions["A"].width = 130
    r = 1
    ws.cell(r, 1, f"{TITULO} · {alvo}").font = Font(bold=True, size=16, color=CORES["titulo"])
    r += 2
    ws.cell(r, 1, "Legenda de cores").font = Font(bold=True, size=12)
    for cor, txt in LEGENDA:
        r += 1
        c = ws.cell(r, 1, txt)
        c.fill = _fill(cor)
    r += 2
    ws.cell(r, 1, "Regras gerais aplicadas").font = Font(bold=True, size=12)
    for t in REGRAS_GERAIS:
        r += 1
        ws.cell(r, 1, "• " + t).alignment = Alignment(wrap_text=True)
    r += 2
    ws.cell(r, 1, "Conferência: regras cumpridas").font = Font(bold=True, size=12)
    for t in ok:
        r += 1
        ws.cell(r, 1, "✔ " + t)
    r += 2
    ws.cell(r, 1, "Conferência: pontos de atenção (o que não coube nas regras)").font = Font(bold=True, size=12)
    for t in exc or ["Nenhum."]:
        r += 1
        ws.cell(r, 1, "• " + t).alignment = Alignment(wrap_text=True)
    r += 2
    ws.cell(r, 1, "Cada setor tem sua aba, com a descrição detalhada acima da escala e os totais no fim de cada linha.").font = Font(italic=True)

    cont = contagens(escala)
    for s in setores:
        ws = wb.create_sheet(s.nome)
        nd = len(DIAS)
        ultima = 1 + nd + 3
        ws.cell(1, 1, f"{TITULO} · {s.nome}").font = Font(bold=True, size=16, color=CORES["titulo"])
        r = 2
        for txt, tipo in descricao_setor(s, escala, exc):
            r += 1
            c = ws.cell(r, 1, txt if tipo is None else "• " + txt)
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ultima)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if tipo is None:
                c.font = Font(bold=True, size=11, color=CORES["titulo"])
            elif len(txt) > 190:
                ws.row_dimensions[r].height = 15 * (len(txt) // 190 + 1)
        r += 1
        # legenda em uma linha de células coloridas
        r += 1
        ws.cell(r, 1, "Legenda:").font = Font(bold=True)
        col = 2
        for cor, txt in LEGENDA:
            c = ws.cell(r, col, txt)
            c.fill = _fill(cor)
            c.font = Font(size=8)
            c.alignment = Alignment(vertical="center", wrap_text=True)
            ws.merge_cells(start_row=r, start_column=col, end_row=r, end_column=col + 5)
            col += 6
        ws.row_dimensions[r].height = 30
        r += 2

        # cabeçalho
        h1, h2 = r, r + 1
        for rr, txt in ((h1, "Funcionário"), (h2, "")):
            c = ws.cell(rr, 1, txt)
            c.fill, c.border, c.alignment, c.font = _fill("data"), BORDA, CENTRO, Font(bold=True)
        ws.merge_cells(start_row=h1, start_column=1, end_row=h2, end_column=1)
        for i, d in enumerate(DIAS):
            col = 2 + i
            for rr, txt in ((h1, f"{d:02d}/01"), (h2, NOMES_DIA[dia_semana(d)])):
                c = ws.cell(rr, col, txt)
                c.fill = _fill("DOM" if dia_semana(d) == 6 and rr == h2 else "data")
                c.border, c.alignment, c.font = BORDA, CENTRO, Font(bold=True, size=8)
            ws.column_dimensions[get_column_letter(col)].width = 6.4
        for j, txt in enumerate(["Folgas", "Dobras", "Dom. folga"]):
            col = 2 + nd + j
            c = ws.cell(h1, col, txt)
            ws.merge_cells(start_row=h1, start_column=col, end_row=h2, end_column=col)
            c.fill, c.border, c.alignment, c.font = _fill("data"), BORDA, CENTRO, Font(bold=True, size=9)
            ws.cell(h2, col).border = BORDA
            ws.column_dimensions[get_column_letter(col)].width = 7.5
        ws.column_dimensions["A"].width = 14
        ws.row_dimensions[h1].height = 16
        ws.row_dimensions[h2].height = 16

        r = h2
        for p in s.pessoas:
            r += 1
            lin = escala[s.nome][p.nome]
            c = ws.cell(r, 1, p.nome)
            c.font, c.border = Font(bold=True), BORDA
            c.alignment = Alignment(vertical="center")
            for i, d in enumerate(DIAS):
                txt, cor = celula(p, lin[d], d)
                c = ws.cell(r, 2 + i, txt)
                c.fill, c.border, c.alignment = _fill(cor), BORDA, CENTRO
                c.font = Font(size=8, bold=cor in ("F", "X", "B"), color="FFFFFF" if cor == "F" else "000000")
            ini, fim = get_column_letter(2), get_column_letter(1 + nd)
            faixa = f"{ini}{r}:{fim}{r}"
            formulas = [f'=COUNTIF({faixa},"FOLGA")', f'=COUNTIF({faixa},"*23:00")',
                        f'=SUMPRODUCT(({ini}${h2}:{fim}${h2}="Dom")*({faixa}="FOLGA"))']
            for j, v in enumerate(formulas):
                c = ws.cell(r, 2 + nd + j, v)
                c.fill, c.border, c.alignment, c.font = _fill("total"), BORDA, CENTRO, Font(bold=True)
            ws.row_dimensions[r].height = 26
        for rotulo, valores in cont[s.nome]:
            r += 1
            c = ws.cell(r, 1, rotulo)
            c.font, c.border, c.fill = Font(bold=True, size=8), BORDA, _fill("total")
            c.alignment = Alignment(wrap_text=True, vertical="center")
            for i, d in enumerate(DIAS):
                c = ws.cell(r, 2 + i, valores.get(d, "–"))
                c.fill, c.border, c.alignment, c.font = _fill("total"), BORDA, CENTRO, Font(size=9, bold=True)
            ws.row_dimensions[r].height = 24
        ws.freeze_panes = ws.cell(h2 + 1, 2)
        ws.page_setup.orientation = "landscape"
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.print_options.horizontalCentered = True
        ws.page_margins.left = ws.page_margins.right = 0.3
    wb.save(caminho)


# ============================== WORD ==============================

def _sombra(cel, cor):
    tc = cel._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), CORES.get(cor, cor))
    tc.append(shd)


def _margens_celula(tabela, cm=0.03):
    tblPr = tabela._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for lado in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:w"), str(int(cm * 567)))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def _texto(cel, txt, tam=5.5, negrito=False, cor=None):
    cel.text = ""
    par = cel.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(0)
    par.paragraph_format.space_before = Pt(0)
    par.paragraph_format.line_spacing = 1.0
    partes = str(txt).split("\n")
    for i, t in enumerate(partes):
        run = par.add_run(t)
        run.font.size = Pt(tam)
        run.bold = negrito
        if cor:
            run.font.color.rgb = RGBColor.from_string(cor)
        if i < len(partes) - 1:
            run.add_break()


def _repetir_cabecalho(linha):
    trPr = linha._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def gerar_word(caminho, escala, ok, exc, setores=None):
    setores = setores or SETORES
    alvo = _alvo(setores)
    if len(setores) == 1:
        ok, exc = ok_do_setor(setores[0], ok), excecoes_do_setor(setores[0], exc)
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
    for lado in ("left_margin", "right_margin"):
        setattr(sec, lado, Cm(0.8))
    sec.top_margin = sec.bottom_margin = Cm(0.7)
    estilo = doc.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(8.5)

    def titulo(txt, tam=16):
        p = doc.add_paragraph()
        run = p.add_run(txt)
        run.bold = True
        run.font.size = Pt(tam)
        run.font.color.rgb = RGBColor.from_string(CORES["titulo"])
        p.paragraph_format.space_after = Pt(4)

    def subtitulo(txt):
        p = doc.add_paragraph()
        run = p.add_run(txt)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor.from_string(CORES["titulo"])
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(0)

    def item(txt, tam=7.5):
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(txt)
        run.font.size = Pt(tam)

    def legenda():
        t = doc.add_table(rows=1, cols=len(LEGENDA))
        t.style = "Table Grid"
        for i, (cor, txt) in enumerate(LEGENDA):
            _sombra(t.rows[0].cells[i], cor)
            _texto(t.rows[0].cells[i], txt, tam=7)

    # página de resumo
    titulo(f"{TITULO} · {alvo}", 18)
    subtitulo("Legenda de cores")
    legenda()
    subtitulo("Regras gerais aplicadas")
    for t in REGRAS_GERAIS:
        item(t, 9)
    subtitulo("Conferência: regras cumpridas")
    for t in ok:
        item(t, 9)
    subtitulo("Conferência: pontos de atenção (o que não coube nas regras)")
    for t in exc or ["Nenhum."]:
        item(t, 8)

    cont = contagens(escala)
    larg_nome, larg_tot, larg_dia = Cm(2.05), Cm(0.85), Cm(0.735)
    for s in setores:
        doc.add_page_break()
        titulo(f"{TITULO} · {s.nome}")
        for txt, tipo in descricao_setor(s, escala, exc):
            if tipo is None:
                subtitulo(txt)
            else:
                item(txt)
        doc.add_page_break()
        titulo(f"{TITULO} · {s.nome} · escala do mês", 13)
        legenda()
        doc.add_paragraph().paragraph_format.space_after = Pt(0)

        ncol = 1 + len(DIAS) + 3
        tab = doc.add_table(rows=2, cols=ncol)
        tab.style = "Table Grid"
        tab.alignment = WD_TABLE_ALIGNMENT.CENTER
        tab.autofit = False
        _margens_celula(tab)
        larguras = [larg_nome] + [larg_dia] * len(DIAS) + [larg_tot] * 3
        cab1, cab2 = tab.rows
        _repetir_cabecalho(cab1)
        _repetir_cabecalho(cab2)
        a = cab1.cells[0].merge(cab2.cells[0])
        _texto(a, "Nome", 6.5, True)
        _sombra(a, "data")
        for i, d in enumerate(DIAS):
            c1, c2 = cab1.cells[1 + i], cab2.cells[1 + i]
            _texto(c1, f"{d:02d}", 6.5, True)
            _texto(c2, NOMES_DIA[dia_semana(d)], 5.5, True)
            _sombra(c1, "data")
            _sombra(c2, "DOM" if dia_semana(d) == 6 else "data")
        for j, txt in enumerate(["Folgas", "Dobras", "Dom. folga"]):
            c = cab1.cells[1 + len(DIAS) + j].merge(cab2.cells[1 + len(DIAS) + j])
            _texto(c, txt, 5.5, True)
            _sombra(c, "data")
        for p in s.pessoas:
            lin = escala[s.nome][p.nome]
            cel = tab.add_row().cells
            _texto(cel[0], p.nome, 5.6, True)
            for i, d in enumerate(DIAS):
                txt, cor = celula(p, lin[d], d)
                _texto(cel[1 + i], txt, 5.2 if "\n" in txt else 6, cor in ("F", "X", "B"),
                       "FFFFFF" if cor == "F" else None)
                if cor != "T":
                    _sombra(cel[1 + i], cor)
            for j, v in enumerate(totais(lin)):
                _texto(cel[1 + len(DIAS) + j], v, 7, True)
                _sombra(cel[1 + len(DIAS) + j], "total")
        for rotulo, valores in cont[s.nome]:
            cel = tab.add_row().cells
            _texto(cel[0], rotulo, 5.2, True)
            _sombra(cel[0], "total")
            for i, d in enumerate(DIAS):
                _texto(cel[1 + i], valores.get(d, "–"), 6.5, True)
                _sombra(cel[1 + i], "total")
            for j in range(3):
                _sombra(cel[1 + len(DIAS) + j], "total")
        for linha in tab.rows:
            el = OxmlElement("w:cantSplit")
            el.set(qn("w:val"), "true")
            linha._tr.get_or_add_trPr().append(el)
            for c, w in zip(linha.cells, larguras):
                c.width = w
    doc.save(caminho)
