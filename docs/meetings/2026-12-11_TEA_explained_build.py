"""Build the TEA explanatory deck on the CIRAIG template (python-pptx)."""
import copy
import sys
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION

OUT = sys.argv[1]
TEAL, GREEN, ORANGE, RED, NAVY, YELLOW = "00A1C0", "0BAC43", "FA961E", "B91E32", "005379", "FDDA64"
GREY, DARK, LIGHT = "6B6B6B", "222222", "EEF7FA"

p = Presentation("tpl.pptx")
L_CONTENT = p.slide_layouts[2]          # 'Texte seul 16pt'
L_SECTION = p.slide_layouts[5]          # '3_Section Bleu + image' (no picture placeholder)

# ---- keep template slide 1 (title) and 8 (thank you); drop the rest --------
keep = {0, 7}
sldIdLst = p.slides._sldIdLst
for i, sldId in reversed(list(enumerate(list(sldIdLst)))):
    if i not in keep:
        p.part.drop_rel(sldId.rId)
        sldIdLst.remove(sldId)
title_slide, thanks_slide = p.slides[0], p.slides[1]
from pptx.opc.packuri import PackURI
thanks_slide.part.partname = PackURI("/ppt/slides/slide99.xml")


def rgb(h):
    return RGBColor.from_string(h)


def shape_by_id(slide, sid):
    for sh in slide.shapes:
        if sh.shape_id == sid:
            return sh


def remove(sh):
    sh._element.getparent().remove(sh._element)


def set_text(sh, text, size=None, bold=None, color=None):
    tf = sh.text_frame
    p0 = tf.paragraphs[0]
    runs = p0.runs
    r0 = runs[0] if runs else p0.add_run()
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    for para in tf.paragraphs[1:]:
        para._p.getparent().remove(para._p)
    r0.text = text
    from pptx.oxml.ns import qn as _qn
    rPr = r0._r.find(_qn("a:rPr"))
    if rPr is not None:
        for hl in rPr.findall(_qn("a:highlight")):
            rPr.remove(hl)
    if size: r0.font.size = Pt(size)
    if bold is not None: r0.font.bold = bold
    if color: r0.font.color.rgb = rgb(color)


# ---- title slide ----------------------------------------------------------
for sid in (140, 141, 149):
    sh = shape_by_id(title_slide, sid)
    if sh is not None:
        remove(sh)
set_text(shape_by_id(title_slide, 151), "Techno-economic layer (TEA) for Paper 2")
shape_by_id(title_slide, 150).width = Inches(8.6)
set_text(shape_by_id(title_slide, 150), "What was built, first results and decisions left  |  Kassem Houssaini, Dec. 2026")
# ---- closing slide: drop the contact block ---------------------------------
for sid in (262, 263, 264, 265, 266, 267, 268):
    sh = shape_by_id(thanks_slide, sid)
    if sh is not None:
        remove(sh)


def box(slide, x, y, w, h, fill=None, line=None, text="", size=14, bold=False, color=DARK,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, shape=MSO_SHAPE.RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name: s.name = name
    if fill:
        s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = rgb(line); s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right"):
        setattr(tf, m, Inches(0.08))
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    lines = text if isinstance(text, list) else [text]
    for k, ln in enumerate(lines):
        para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        para.alignment = align
        segs = ln if isinstance(ln, list) else [(ln, {})]
        for seg, opt in segs:
            r = para.add_run(); r.text = seg
            r.font.size = Pt(opt.get("size", size)); r.font.bold = opt.get("bold", bold)
            r.font.color.rgb = rgb(opt.get("color", color))
    return s


def tbox(slide, x, y, w, h, text, size=14, bold=False, color=DARK, align=PP_ALIGN.LEFT, bullets=False,
         anchor=MSO_ANCHOR.TOP, space=6):
    s = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = s.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.02)
    lines = text if isinstance(text, list) else [text]
    for k, ln in enumerate(lines):
        para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(space)
        segs = ln if isinstance(ln, list) else [(ln, {})]
        if bullets:
            pPr = para._p.get_or_add_pPr()
            pPr.set("marL", str(Emu(Inches(0.22)))); pPr.set("indent", str(-Emu(Inches(0.22))))
            from pptx.oxml.ns import qn
            bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
            pPr.append(bu)
        for seg, opt in segs:
            r = para.add_run(); r.text = seg
            r.font.size = Pt(opt.get("size", size)); r.font.bold = opt.get("bold", bold)
            r.font.color.rgb = rgb(opt.get("color", color))
    return s


def arrow(slide, x, y, w, h, color=GREY):
    a = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    a.fill.solid(); a.fill.fore_color.rgb = rgb(color); a.line.fill.background(); a.shadow.inherit = False
    return a


def content(title, notes=None):
    s = p.slides.add_slide(L_CONTENT)
    s.shapes.title.text = title
    body = [ph for ph in s.placeholders if ph.placeholder_format.idx == 1]
    for ph in body:
        remove(ph)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def section(num, title, sub):
    s = p.slides.add_slide(L_SECTION)
    for ph in s.placeholders:
        idx = ph.placeholder_format.idx
        if idx == 0: ph.text = f"{num}. {title}"
        elif idx == 1: ph.text = sub
    return s


def table(slide, x, y, w, h, rows, col_w, header_fill=TEAL, size=12, first_bold=True):
    t = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h)).table
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.06)
            c.margin_top = c.margin_bottom = Inches(0.03)
            tf = c.text_frame; tf.word_wrap = True
            para = tf.paragraphs[0]; para.text = ""
            r = para.add_run(); r.text = str(val)
            r.font.size = Pt(size)
            if i == 0:
                r.font.bold = True; r.font.color.rgb = rgb("FFFFFF")
                c.fill.solid(); c.fill.fore_color.rgb = rgb(header_fill)
            else:
                r.font.color.rgb = rgb(DARK)
                r.font.bold = first_bold and j == 0
                c.fill.solid(); c.fill.fore_color.rgb = rgb("FFFFFF" if i % 2 else LIGHT)
    return t


# ============================================================================
# 2. Why
s = content("Why add cost to Paper 2", notes="Without cost every optimum sits on the edge of the design grid.")
tbox(s, 0.6, 1.6, 5.6, 3.6, [
    [("The problem", {"bold": True, "color": TEAL, "size": 18})],
    "Every optimum sits on the edge of the design grid: 180 °C for HTC, 50 days for B's digester.",
    "Nothing in the LCA grows with equipment size: a longer digester gives more methane and lower GWP, with no penalty.",
    [("What cost adds", {"bold": True, "color": GREEN, "size": 18})],
    "A bigger digester or reactor costs more. The best design becomes a balance, and it can sit inside the grid.",
], size=16, space=10)
for k, (lab, gwp, cost, col) in enumerate([("B at 30 d", "GWP: good", "Cost: lowest", GREEN),
                                           ("B at 40 d", "GWP: better", "Cost: middle", ORANGE),
                                           ("B at 50 d", "GWP: best", "Cost: highest", RED)]):
    x = 6.8 + k * 2.0
    box(s, x, 2.0, 1.8, 0.7, fill=TEAL, text=lab, size=16, bold=True, color="FFFFFF", align=PP_ALIGN.CENTER)
    box(s, x, 2.85, 1.8, 0.6, fill=LIGHT, text=gwp, size=14, align=PP_ALIGN.CENTER)
    box(s, x, 3.55, 1.8, 0.6, fill=LIGHT, text=cost, size=14, color=col, bold=True, align=PP_ALIGN.CENTER)
tbox(s, 6.8, 4.45, 5.8, 1.2, "Without cost, 50 d always wins. With cost, 30 or 40 d can win.",
     size=16, bold=True, color=NAVY)

# 3. Phases
s = content("What was done, phase by phase")
ph = [("Phase 0", "Literature", "TEA papers in your Zotero (HTC, AD, upgrading), textbooks (Towler, Turton, Seider)", TEAL),
      ("Phase 1", "Cost data", "Cost table (152 lines, each with source and page), plant sizes, official 2025 prices", GREEN),
      ("Phase 2", "Design note", "Every cost equation written out, two pre-checks on main_v5", ORANGE),
      ("Phase 3", "Code and first results", "Cost module, 28 tests reproducing published numbers, cost in steps 13b, 13, 14", RED)]
for k, (a, b, c, col) in enumerate(ph):
    x = 0.6 + k * 3.1
    box(s, x, 1.7, 2.8, 0.75, fill=col, text=[[(a, {"bold": True, "size": 14, "color": "FFFFFF"})],
                                            [(b, {"bold": True, "size": 18, "color": "FFFFFF"})]],
        align=PP_ALIGN.CENTER)
    box(s, x, 2.55, 2.8, 2.1, fill=LIGHT, text=c, size=14, anchor=MSO_ANCHOR.TOP)
    if k < 3:
        arrow(s, x + 2.82, 1.95, 0.26, 0.3)
tbox(s, 0.6, 5.0, 12.0, 1.0, [
    "Everything is on GitHub (branch paper2-dev, commits titled [TEA]) and recorded in the decision log, F40 to F50.",
    "Nothing in ADM1, the balances or the LCA was changed: cost is computed after the sweep, from what the rows store."],
    size=14, color=GREY)

# Section 1
section(1, "How a cost is computed", "From what the sweep stores to CAD per tonne of dry matter")

# 5. Flow
s = content("From a sweep row to a cost per tonne of dry matter")
steps = [("1", "Sweep row", "flows per t DM: slurry, hydrochar, biogas, heat, electricity"),
         ("2", "Size each unit", "reactor volume, digester volume, exchanger area, t/h"),
         ("3", "Purchase cost", "published cost line, brought to 2025 CAD"),
         ("4", "Installed capital", "x 3.2 installation, x 1.89 site, engineering, contingency"),
         ("5", "Cost per t DM", "capital per year + running costs - sales")]
cols = [TEAL, TEAL, GREEN, GREEN, NAVY]
for k, (n, a, b) in enumerate(steps):
    x = 0.6 + k * 2.5
    box(s, x, 1.75, 2.2, 0.55, fill=cols[k], text=f"{n}. {a}", size=15, bold=True, color="FFFFFF",
        align=PP_ALIGN.CENTER)
    box(s, x, 2.35, 2.2, 1.45, fill=LIGHT, text=b, size=14, anchor=MSO_ANCHOR.TOP)
    if k < 4:
        arrow(s, x + 2.22, 1.88, 0.26, 0.3)
box(s, 0.6, 4.2, 12.1, 0.9, fill="FFFFFF", line=TEAL,
    text=[[("Cost per t DM  =  ", {"bold": True, "size": 18, "color": NAVY}),
           ("(capital x recovery factor + fixed costs) / t DM per year  +  energy, water, reagents  -  biomethane  -  hydrochar heat",
            {"size": 16})]], align=PP_ALIGN.CENTER)
tbox(s, 0.6, 5.35, 12.1, 1.0, [
    "Recovery factor: 7 % over 25 years = 0.0858 per year. Maintenance 5 % of capital per year. Labour: 3 shift positions, 24/7.",
    "Gate fees are left out: a fee paid equally by A and B does not change which one is cheaper."], size=14, color=GREY)

# 6. Units
s = content("Each unit: how it is sized and where its price comes from")
rows = [["Unit", "Sized by", "Cost source"],
        ["HTC reactor", "volume = flow x residence time; wall thickness from the pressure at T", "Towler & Sinnott 2008, stainless vessel by shell mass"],
        ["Heat exchangers", "area from the heat recovered", "Towler, shell and tube"],
        ["Filter press", "dry hydrochar, t/yr", "Medina-Martos 2020, scaled with exponent 0.6"],
        ["Belt dryer", "wet hydrochar, t/h", "Bagheri & Wetterlund 2023, vendor module"],
        ["Boiler, flue gas", "heat duty; fuel burned", "Towler fired heater; US EPA (NOx, extended down); IIASA (dust filter)"],
        ["Digesters", "volume = daily feed x retention time", "Medina-Martos vendor tank, exponent 0.6; Ontario curve as check"],
        ["Upgrading (PSA)", "raw biogas, Nm3/h", "Barbera 2019"],
        ["Centrifuge (B)", "digestate solids, t/h", "Seider 2017, smallest machine as floor"]]
table(s, 0.6, 1.6, 12.1, 4.6, rows, [2.3, 4.7, 5.1], size=13)
tbox(s, 0.6, 6.35, 12.1, 0.5, "Each line is in docs/tea_cost_data.csv with its page or table, and reproduced by a test where the source gives a worked example.",
     size=12, color=GREY)

# 7. Prices
s = content("Prices and economic basis (2025 CAD)")
cards = [("810.7", "CEPCI 2025", "cost index used to bring old prices to 2025", TEAL),
         ("1.40 / 1.58", "CAD per USD / EUR", "Bank of Canada, 2025 averages", TEAL),
         ("6.7 to 31", "c/kWh electricity", "Hydro-Quebec 2025 comparison; Yukon tariff", GREEN),
         ("1.6 to 17", "CAD/GJ natural gas", "each utility's 2025 rates, plant-sized customer", GREEN),
         ("36.34", "CAD/GJ biomethane", "BC regulated maximum: an upper bound", ORANGE),
         ("31.6 to 41", "CAD/h operator wage", "Job Bank, by province", ORANGE)]
for k, (big, lab, sub, col) in enumerate(cards):
    x = 0.6 + (k % 3) * 4.1; y = 1.65 + (k // 3) * 2.3
    box(s, x, y, 3.8, 2.05, fill=LIGHT, text=[[(big, {"size": 30, "bold": True, "color": col})],
                                              [(lab, {"size": 16, "bold": True})],
                                              [(sub, {"size": 13, "color": GREY})]], align=PP_ALIGN.CENTER)
tbox(s, 0.6, 6.4, 12.1, 0.5, "Discount rate 7 %, lifetime 25 years, maintenance 5 %: your central values; the source ranges are sampled (slide 10).",
     size=13, color=GREY)

# 8. Plant size
s = content("Plant size changes the cost per tonne, not the LCA")
rows = [["t DM per day", "Small", "Medium", "Large"],
        ["Sewage sludge", "8.8", "25", "260"],
        ["Food waste", "3.3", "21.9", "63"],
        ["OFMSW", "4.4", "29.6", "85"],
        ["Dairy manure", "3.8", "10.2", "25.4"]]
table(s, 0.6, 1.7, 6.2, 2.6, rows, [2.3, 1.3, 1.3, 1.3], size=14)
tbox(s, 0.6, 4.5, 6.2, 1.5, "Sizes come from real plants in the literature (Bagheri, Medina-Martos, Moriarty, Cowley & Brorsen, Lauer).",
     size=13, color=GREY)
box(s, 7.3, 1.7, 5.4, 2.3, fill=NAVY, text=[[("2,700 vs 140", {"size": 36, "bold": True, "color": "FFFFFF"})],
                                          [("CAD/t DM of labour at 3.3 vs 63 t DM per day", {"size": 15, "color": "FFFFFF"})]],
    align=PP_ALIGN.CENTER)
tbox(s, 7.3, 4.2, 5.4, 2.0, [
    "Small plants pay the same crew for fewer tonnes.",
    "Labour is the same for A and B, so it cancels in A minus B, but it drives the size effect.",
    "Each result is shown for the three sizes."], size=15, bullets=True)

# 9. Uncertainty
s = content("Cost uncertainty is drawn like process uncertainty")
dims = [("Capital estimate", "x 0.7 to 1.3"), ("Digester exponent", "0.5 to 0.85"), ("Heat exchanger U", "300 to 1,500 W/m2/K"),
        ("Maintenance", "3 to 8 % per year"), ("Discount rate", "5 to 10 %"), ("Lifetime", "20 to 30 years"),
        ("Flue gas (NOx) capital", "x 0.2 to 1.0"), ("Electricity price", "low to high of its source"),
        ("Gas price", "low to high of its source"), ("Operator wage", "low to high of Job Bank")]
for k, (a, b) in enumerate(dims):
    x = 0.6 + (k % 5) * 2.45; y = 1.7 + (k // 5) * 1.55
    box(s, x, y, 2.25, 1.35, fill=LIGHT, text=[[(a, {"bold": True, "size": 14})], [(b, {"size": 14, "color": TEAL})]],
        align=PP_ALIGN.CENTER)
tbox(s, 0.6, 5.0, 12.1, 1.3, [
    "One random draw per sample, paired with the 100 process samples by sample number (Latin hypercube, fixed seed).",
    "So \"B is cheaper in 85 % of samples\" covers price and cost-method uncertainty as well as process uncertainty.",
    "The biomethane price is not sampled: its low end is not yet sourced."], size=15, bullets=True)

# Section 2
section(2, "How cost enters the optimisation", "Steps 13b, 13 and 14, with a worked example")

# 11. Step 13b example
s = content("Step 13b: one design per pathway, now chosen on four scores")
rows = [["Design", "GWP (kg CO2 eq)", "Human health", "Ecosystem", "Cost (CAD/t DM)"],
        ["B at 30 d", "-120", "5.00", "2.0", "40"],
        ["B at 40 d", "-126", "4.90", "2.0", "49"],
        ["B at 50 d", "-129", "4.85", "2.0", "58"]]
table(s, 0.6, 1.7, 7.6, 1.9, rows, [1.6, 1.6, 1.5, 1.3, 1.6], size=14)
tbox(s, 0.6, 3.75, 7.6, 0.5, "Illustrative numbers: averages over the 100 samples for one case.", size=12, color=GREY)
tbox(s, 8.6, 1.7, 4.1, 4.4, [
    [("1. Keep the designs that are not beaten on every score", {"bold": True})],
    "Here all three stay: B50 is greenest, B30 cheapest.",
    [("2. Score how much worse each design is than the best, per objective", {"bold": True})],
    "This is the \"regret\" (next slide).",
    [("3. Keep the design whose worst regret is smallest", {"bold": True})],
    "Never the best on everything, never far from the best on anything. No weights between cost and environment."],
    size=14, space=6)
box(s, 0.6, 4.4, 7.6, 1.6, fill=LIGHT, text=[
    [("Then step 13 compares A and B at their chosen designs, sample by sample: ", {"size": 15}),
     ("\"A cheaper in 15 % of samples\" = robust B on cost", {"size": 15, "bold": True, "color": NAVY})],
    [("Step 14 finds rules for the uncertain cases, e.g. \"B cheaper when the plant is above X t/day\".", {"size": 15})]],
    anchor=MSO_ANCHOR.MIDDLE)

# 12. Regret
s = content("The open question: how to measure \"how much worse\"")
box(s, 0.6, 1.65, 5.9, 0.6, fill=TEAL, text="Relative regret (your F35 choice)", size=17, bold=True, color="FFFFFF")
tbox(s, 0.6, 2.35, 5.9, 2.1, [
    "Worse by what share of the best value.",
    "GWP: B30 is (129 - 120) / 129 = 7 % worse than B50.",
    "Keeps real sizes: a 4 % spread counts as 4 %, a 30 % spread as 30 %.",
    [("Breaks for cost near zero: ", {"bold": True, "color": RED}),
     ("if the best design nets 2 CAD/t, a design at 11 is 450 % worse.", {})]],
    size=14, bullets=True, space=5)
box(s, 6.8, 1.65, 5.9, 0.6, fill=ORANGE, text="Range regret (option a, accepted in F46)", size=17, bold=True, color="FFFFFF")
tbox(s, 6.8, 2.35, 5.9, 2.1, [
    "Best design = 0, worst design = 1, for each objective.",
    "GWP: B30 = 1, B40 = 0.33, B50 = 0.",
    "Works with negative costs.",
    [("Inflates small differences: ", {"bold": True, "color": RED}),
     ("a 4 % GWP spread weighs as much as a 30 % ecosystem spread. That is why F35 chose relative.", {})]],
    size=14, bullets=True, space=5)
box(s, 0.6, 4.75, 12.1, 1.5, fill=LIGHT, line=GREEN, text=[
    [("Fix for relative regret: ", {"bold": True, "size": 16, "color": GREEN}),
     ("divide the cost difference by the cost before sales (gross cost), which is always positive.", {"size": 16})],
    [("Same example: best gross cost 400 CAD/t, design at 9 CAD/t more: 2.3 % worse instead of 450 %.", {"size": 15})]],
    anchor=MSO_ANCHOR.MIDDLE)

# 13. Recommendation
s = content("Recommendation: keep relative regret, scale cost by its gross cost")
recs = [("Consistent with F35", "The three impacts keep the method you chose and justified; only cost gets a safe scale.", TEAL),
        ("No inflated spreads", "A small difference stays small, for impacts and for cost.", GREEN),
        ("Works with net revenue", "Gross cost stays positive even when sales exceed costs.", ORANGE)]
for k, (a, b, col) in enumerate(recs):
    x = 0.6 + k * 4.1
    box(s, x, 1.7, 3.8, 0.6, fill=col, text=a, size=16, bold=True, color="FFFFFF", align=PP_ALIGN.CENTER)
    box(s, x, 2.35, 3.8, 1.3, fill=LIGHT, text=b, size=14, anchor=MSO_ANCHOR.TOP)
rows = [["Medium plants, main_v5", "Relative + gross scale", "Range"],
        ["A cells choosing 200 °C (of 132)", "12", "44"],
        ["B cells choosing 30 d", "23", "48"],
        ["Impact verdicts (robust A / B / uncertain, GWP)", "10 / 94 / 28", "8 / 95 / 29"]]
table(s, 0.6, 4.0, 12.1, 1.9, rows, [6.1, 3.0, 3.0], size=14)
tbox(s, 0.6, 6.1, 12.1, 0.6, "Both are computed; the verdicts barely change, the chosen designs do.", size=14, color=GREY)

# Section 3
section(3, "First results on main_v5", "Provisional: A's digester and the upgrading unit are not costed yet")

# 15. HRT chart
s = content("Cost moves B's digester off the 50-day edge")
cd = CategoryChartData()
cd.categories = ["30 d", "40 d", "50 d"]
cd.add_series("Without cost", (0, 0, 132))
cd.add_series("With cost, relative", (23, 29, 80))
cd.add_series("With cost, range", (48, 12, 72))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.6), Inches(7.6), Inches(4.6), cd)
ch = gf.chart
ch.has_title = True; ch.chart_title.text_frame.text = "B cells by chosen retention time (medium plants, 132 cells)"
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False
ch.legend.font.size = Pt(12)
for ser, col in zip(ch.series, (GREY, TEAL, ORANGE)):
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(col)
pl = ch.plots[0]; pl.has_data_labels = True
pl.data_labels.font.size = Pt(12); pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ch.value_axis.has_major_gridlines = False; ch.value_axis.tick_labels.font.size = Pt(12)
ch.category_axis.tick_labels.font.size = Pt(12)
tbox(s, 8.6, 1.8, 4.1, 4.4, [
    [("Without cost, every B cell picks 50 d.", {"bold": True})],
    "With cost, 40 to 60 of 132 cells pick 30 or 40 d.",
    "For A, 200 °C goes from 2 cells to 12 (relative) or 44 (range).",
    [("The best design is leaving the grid edge, so the next run needs 15 to 25 d for B and 120 min for HTC.", {"bold": True, "color": NAVY})]],
    size=15, bullets=True, space=8)

# 16. Verdicts
s = content("Cost verdicts, medium plants (5 provinces so far)")
rows = [["Waste", "Robust B", "Uncertain", "Robust A", "Why"],
        ["Food waste", "15", "0", "0", "B sells about 440 CAD/t DM of biomethane"],
        ["OFMSW", "15", "0", "0", "same reason"],
        ["Sewage sludge", "4", "11", "0", "less methane, closer race"],
        ["Dairy manure", "0", "2", "13 *", "* probably an artefact: A's digester is not costed"]]
table(s, 0.6, 1.7, 12.1, 2.6, rows, [2.2, 1.3, 1.3, 1.3, 6.0], size=14)
tbox(s, 0.6, 4.6, 12.1, 1.8, [
    "Provinces with a cost verdict: AB, MB, NS, ON, SK (60 of 132 cells). Water or sewer rates are still missing for QC, BC, NB, PE, NL, YT.",
    "Robust = A (or B) cheaper in at least 80 % of the 100 samples, as for the impacts.",
    "Adding A's digester can only raise A's cost: food waste and OFMSW will stay robust B."], size=15, bullets=True, space=8)

# 17. Caveats
s = content("What these first results do not include yet")
cav = [("Not costed on main_v5", "A's digester and the upgrading unit: main_v5 does not store their size. The next run does.", RED),
       ("Raw impacts", "The impacts are the raw rows, without the corrections of steps 9 to 12.", ORANGE),
       ("Hydrochar heat price", "Valued at natural gas for now; switching to the LCA's heat mix by province (your decision today).", ORANGE),
       ("Biomethane price", "BC regulated maximum, an upper bound: B's advantage may be overstated.", TEAL)]
for k, (a, b, col) in enumerate(cav):
    y = 1.7 + k * 1.15
    box(s, 0.6, y, 3.4, 0.95, fill=col, text=a, size=16, bold=True, color="FFFFFF")
    box(s, 4.1, y, 8.6, 0.95, fill=LIGHT, text=b, size=15)

# Section 4
section(4, "Decisions and next steps", "What is settled, what I need from you")

# 19. Decisions
s = content("Your decisions so far, and the one left")
done = ["Gate fees out; 2025 CAD; biomethane at the RNG offtake price",
        "Reactor as a stainless pressure vessel (Towler)",
        "Digester exponent 0.6 (fitted on 16 European plants)",
        "Discount 7 %, lifetime 25 years, maintenance 5 %",
        "CEPCI 2025 = 810.7; public official prices may be used",
        "Flue gas: EPA NOx equations extended down",
        "Hydrochar heat priced like the LCA's heat mix",
        "Missing water and sewer rates: quick search, else averages"]
box(s, 0.6, 1.6, 6.3, 0.55, fill=GREEN, text="Settled", size=16, bold=True, color="FFFFFF")
tbox(s, 0.6, 2.25, 6.3, 4.2, done, size=14, bullets=True, space=4)
box(s, 7.3, 1.6, 5.4, 0.55, fill=ORANGE, text="To decide", size=16, bold=True, color="FFFFFF")
box(s, 7.3, 2.25, 5.4, 3.0, fill=LIGHT, text=[
    [("Regret in step 13b", {"bold": True, "size": 17})],
    [("Recommended: relative regret (F35) for the three impacts, and cost divided by its gross cost.", {"size": 15})],
    [("Alternative: range regret for all four (inflates small spreads).", {"size": 15, "color": GREY})]],
    anchor=MSO_ANCHOR.TOP)

# 20. Next steps
s = content("Next steps")
nx = [("1", "Heat-mix fuel prices", "oil, coal, propane, wood by province, to price hydrochar heat like the LCA", TEAL),
      ("2", "Water and sewer", "missing cities searched; averages where none is found", TEAL),
      ("3", "Next sweep (you)", "B at 15 to 40 d, HTC at 60, 120, 240 min; stores A's digester and upgrading size", ORANGE),
      ("4", "Full costing", "both pathways complete, verdicts by province, waste and plant size; decision guide with cost", GREEN)]
for k, (n, a, b, col) in enumerate(nx):
    x = 0.6 + k * 3.1
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 1.0), Inches(1.75), Inches(0.8), Inches(0.8))
    c.fill.solid(); c.fill.fore_color.rgb = rgb(col); c.line.fill.background(); c.shadow.inherit = False
    tf = c.text_frame; tf.paragraphs[0].alignment = PP_ALIGN.CENTER; r = tf.paragraphs[0].add_run(); r.text = n
    r.font.size = Pt(22); r.font.bold = True; r.font.color.rgb = rgb("FFFFFF")
    box(s, x, 2.75, 2.8, 0.6, text=a, size=16, bold=True, align=PP_ALIGN.CENTER)
    box(s, x, 3.4, 2.8, 2.0, fill=LIGHT, text=b, size=14, anchor=MSO_ANCHOR.TOP)

# move the thank-you slide to the end
lst = p.slides._sldIdLst
ids = list(lst)
lst.remove(ids[1]); lst.append(ids[1])
p.save(OUT)
print("slides", len(p.slides))
