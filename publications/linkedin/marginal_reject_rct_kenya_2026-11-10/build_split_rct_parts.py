from pathlib import Path
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\Nevo\Downloads\behavioural credit scoring - underwrite to collect rct\publications\linkedin\marginal_reject_rct_kenya_2026-11-10")
OUT = ROOT / "parts"
SRC = ROOT / "USING_RCTS_TO_EVALUATE_MARGINAL_REJECTED_APPLICANTS_KENYA_CLEAN_LINKED_EDITION.md"
source = SRC.read_text(encoding="utf-8-sig")
raw_lines = source.splitlines()
code_start = next(i for i, line in enumerate(raw_lines) if line.startswith("import hashlibimport hmacdef rct_underwriting_router"))
code_end = next(i for i in range(code_start + 1, len(raw_lines)) if raw_lines[i].startswith("This implementation is illustrative"))
router_code = [
    "```python",
    "import hashlib",
    "import hmac",
    "",
    "def rct_underwriting_router(",
    "    applicant_id: str,",
    "    experiment_id: str,",
    "    score: int,",
    "    eligible: bool,",
    "    secret_key: bytes,",
    ") -> str:",
    '    """Assign an eligible marginal applicant to a trial route."""',
    '    if score >= 600:',
    '        return "STANDARD_UNDERWRITING"',
    '    if score < 500:',
    '        return "OUTSIDE_MARGINAL_BAND"',
    '    if not eligible:',
    '        return "NOT_ELIGIBLE_FOR_EXPERIMENT"',
    "",
    '    message = f"{experiment_id}:{applicant_id}".encode("utf-8")',
    '    digest = hmac.new(secret_key, message, hashlib.sha256).digest()',
    '    allocation = int.from_bytes(digest, byteorder="big") % 100',
    "",
    '    if allocation < 20:',
    '        return "TREATMENT_OFFER"',
    '    return "CONTROL_CURRENT_POLICY"',
    "```",
]
raw_lines[code_start:code_end] = router_code
for i, line in enumerate(raw_lines):
    if line.startswith("This implementation is illustrative and should be incorporated"):
        raw_lines[i] = (
            "This illustrative function assigns an experimental route; `TREATMENT_OFFER` identifies an offer for the trial, "
            "not an automatic approval or disbursement. It assumes that mandatory identity, affordability, fraud and product "
            "eligibility checks have already been completed. The keyed hash gives stable pseudorandom assignment for a given "
            "experiment and applicant, with an approximately 20% treatment share in a sufficiently large pool. If the protocol "
            "requires an exact allocation within score or other strata, use an auditable blocked-randomisation service. "
            "Production deployment should use controlled key management, versioned experiment configuration, access restrictions "
            "and independent audit logging. Preserve each applicant's initial assignment across reapplications and record "
            "pre-randomisation exclusions with their reasons."
        )
        break
source = "\n".join(raw_lines)
lines = source.splitlines()

def font(size, bold=False):
    path = Path(r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf")
    return ImageFont.truetype(str(path), size)

def wrapped(draw, text, fnt, width):
    out = []
    for para in text.split("\n"):
        words = para.split()
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if draw.textbbox((0, 0), trial, font=fnt)[2] <= width:
                line = trial
            else:
                if line: out.append(line)
                line = word
        out.append(line)
    return out

def box(draw, rect, title, body, title_font, body_font, fill="#EAF2F8", outline="#2F6690"):
    x1, y1, x2, y2 = rect
    draw.rounded_rectangle(rect, radius=24, fill=fill, outline=outline, width=4)
    title_lines = wrapped(draw, title, title_font, x2-x1-36)
    body_lines = wrapped(draw, body, body_font, x2-x1-42)
    title_h = title_font.size + 8
    body_h = body_font.size + 10
    total = len(title_lines)*title_h + 12 + len(body_lines)*body_h
    y = y1 + max(18, (y2-y1-total)//2)
    for text in title_lines:
        bbox = draw.textbbox((0,0), text, font=title_font)
        draw.text((x1+(x2-x1-(bbox[2]-bbox[0]))/2, y), text, font=title_font, fill="#17324D")
        y += title_h
    y += 8
    for text in body_lines:
        bbox = draw.textbbox((0,0), text, font=body_font)
        draw.text((x1+(x2-x1-(bbox[2]-bbox[0]))/2, y), text, font=body_font, fill="#243746")
        y += body_h

def arrow(draw, start, end, color="#527A9A", width=6):
    import math
    draw.line([start, end], fill=color, width=width)
    angle = math.atan2(end[1]-start[1], end[0]-start[0])
    length, spread = 24, 0.58
    p1 = (end[0]-length*math.cos(angle-spread), end[1]-length*math.sin(angle-spread))
    p2 = (end[0]-length*math.cos(angle+spread), end[1]-length*math.sin(angle+spread))
    draw.polygon([end, p1, p2], fill=color)

def draw_budget_figure(path):
    im = Image.new("RGB", (1800, 1120), "white")
    d = ImageDraw.Draw(im)
    d.text((90, 38), "Loss budget and recruitment capacity", font=font(42, True), fill="#17324D")
    d.text((92, 100), "Illustrative assumptions: KES 2.5 million budget; KES 500 facility; 40% PD; 100% LGD", font=font(25), fill="#526575")
    d.text((92, 172), "BUDGET CAPACITY", font=font(27, True), fill="#2F6690")
    top = [(100,235,465,455),(535,235,900,455),(970,235,1335,455),(1405,235,1770,455)]
    cards = [
        ("EXPECTED-LOSS BUDGET", "KES 2,500,000 available for the experimental portfolio"),
        ("EXPECTED LOSS PER LOAN", "KES 500 × 40% assumed PD × 100% assumed LGD = KES 200"),
        ("BUDGET-BASED CAPACITY", "KES 2,500,000 ÷ KES 200 = 12,500 treatment loans"),
        ("ELIGIBLE RECRUITMENT POOL", "At 20% treatment allocation, approximately 62,500 eligible applicants"),
    ]
    for i in range(3): arrow(d, (top[i][2]+12,345), (top[i+1][0]-14,345))
    for r,(t,b) in zip(top,cards): box(d,r,t,b,font(23,True),font(23))
    d.text((92, 520), "STATISTICAL POWER", font=font(27, True), fill="#2F6690")
    left=(150,585,850,790); right=(1050,585,1650,790)
    box(d,left,"POWER-CALCULATION INPUTS","Baseline event rate · minimum detectable effect · significance level α · target power · allocation · attrition",font(24,True),font(23),fill="#F4F7FA")
    box(d,right,"POWERED SAMPLE SIZE","Pre-specified sample size calculated from the selected design and outcome",font(24,True),font(23),fill="#F4F7FA")
    arrow(d,(left[2]+15,688),(right[0]-15,688))
    final=(250,900,1550,1055)
    box(d,final,"FINAL RECRUITMENT PLAN","Reconcile the powered sample requirement with the loss-budget capacity before setting enrolment",font(27,True),font(24),fill="#FFF4D6",outline="#B58A2B")
    d.line([(1587,top[3][3]+8),(1725,top[3][3]+8),(1725,870),(1500,870)],fill="#527A9A",width=6)
    arrow(d,(1500,870),(1500,final[1]-15))
    arrow(d,(1350,right[3]+8),(1160,final[1]-15))
    im.save(path, dpi=(240,240), optimize=True)

def draw_evaluation_figure(path):
    im = Image.new("RGB", (1800, 1320), "white")
    d = ImageDraw.Draw(im)
    d.text((90, 38), "Evaluation and governed learning", font=font(42, True), fill="#17324D")
    title_font, body_font = font(25, True), font(23)
    a=(650,145,1150,300); b=(100,430,750,635); c=(1050,430,1700,635)
    dv=(1050,735,1700,925); e=(575,735,1225,925); f=(100,1030,750,1215); g=(1050,1030,1700,1215)
    arrow(d,(900,305),(425,415)); arrow(d,(900,305),(1375,415))
    arrow(d,(755,530),(890,735)); arrow(d,(1375,645),(1375,720)); arrow(d,(1050,830),(910,830))
    arrow(d,(575,830),(425,1020)); arrow(d,(750,1120),(1035,1120))
    # Feedback to the next eligible cohort, routed around the perimeter.
    d.line([(1700,1120),(1750,1120),(1750,220),(1165,220)],fill="#527A9A",width=6)
    arrow(d,(1175,220),(1158,220))
    box(d,a,"PRE-SPECIFIED ANALYSIS","Common outcomes, analysis plan and decision criteria",title_font,body_font)
    box(d,b,"OFFER EFFECT","Estimate effects on outcomes observed in both trial arms",title_font,body_font,fill="#F4F7FA")
    box(d,c,"REPAYMENT PERFORMANCE","Assess repayment outcomes among applicants who received an offer and borrowed",title_font,body_font,fill="#F4F7FA")
    box(d,dv,"MODEL DEVELOPMENT AND VALIDATION","Use financed-applicant evidence with independent validation",title_font,body_font)
    box(d,e,"RISK, COMPLIANCE AND MANAGEMENT REVIEW","Interpret both evidence streams against the pre-specified criteria",font(22,True),font(22),fill="#FFF4D6",outline="#B58A2B")
    box(d,f,"POLICY DECISION","Maintain, refine or stage a change under governance",title_font,body_font)
    box(d,g,"VERSIONED POLICY AND MONITORING","Monitor the next eligible cohort and record mature outcomes",font(22,True),font(22))
    im.save(path,dpi=(240,240),optimize=True)

draw_budget_figure(ROOT / "assets" / "02_LOSS_BUDGET_AND_SAMPLE_SIZE.png")
draw_evaluation_figure(ROOT / "assets" / "04_EVALUATION_AND_GOVERNED_LEARNING.png")

headings = [
"1. Introduction",
"2. Theoretical Foundation: Selection Bias and Reject Inference",
"3. Kenyan Digital Credit Market and Alternative Data",
"4. Proposed Experimental Architecture for Kenya",
"5. Experimental Credit Facility and Financial Risk Budget",
"6. Statistical Design, Sample Size and Experimental Validity",
"7. Regulatory Compliance and Consumer Protection",
"8. Model Recalibration and Integration into the Underwriting System",
"9. Proposed Implementation Roadmap",
"10. Discussion: Implications for Financial Inclusion and Credit-Risk Management",
"11. Conclusion",
"12. Technical and methodological notes for implementation",
"References",
"## Diagram appendix",
]
idx = {h: lines.index(h) for h in headings}

figure_blocks = {
    2: ("Figure 2. Loss budget and recruitment capacity",
        "![Figure 2. Loss budget and recruitment capacity. At the stated assumptions, expected loss is KES 200 per experimental loan. The resulting budget capacity is distinct from the formal statistical power calculation.](../assets/02_LOSS_BUDGET_AND_SAMPLE_SIZE.png)"),
    3: ("Figure 3. Data and experimental allocation",
        "![Figure 3. Data and experimental allocation. The research protocol links data permissions, evidence quality, eligibility, reproducible assignment and outcome capture.](../assets/03_RCT_DATA_AND_ALLOCATION.png)"),
    4: ("Figure 4. Evaluation and governed learning",
        "![Figure 4. Evaluation and governed learning. The evaluation separates offer effects on common outcomes from repayment performance among financed applicants, then routes evidence through validation and management review.](../assets/04_EVALUATION_AND_GOVERNED_LEARNING.png)"),
    5: ("Figure 5. Implementation and governance roadmap",
        "![Figure 5. Implementation and governance roadmap. This figure renders the seven stages and deliverables in Table 1 as a sequential implementation path, preserving the source activities and outputs.](../assets/05_IMPLEMENTATION_GOVERNANCE_ROADMAP.png)"),
}
def insert_before(lines_part, marker, block):
    i = lines_part.index(marker)
    lines_part[i:i] = ["", block[0], block[1], ""]

p1_body = lines[idx[headings[0]]:idx[headings[6]]]
p1_body = [x.replace("](assets/", "](../assets/") for x in p1_body]
insert_before(p1_body, headings[5], figure_blocks[2])
p1_body += ["", figure_blocks[3][0], figure_blocks[3][1], ""]

p2_body = lines[idx[headings[6]]:idx["References"]]
p2_body += [""] + lines[idx[headings[11]]:idx["## Diagram appendix"]]
insert_before(p2_body, headings[8], figure_blocks[4])
insert_before(p2_body, headings[9], figure_blocks[5])

references = [x for x in lines[idx["References"] + 1:idx[headings[11]]]
              if x.strip() and x.strip() not in ("IEEE referencing style", "---")]
title_base = lines[0].strip()
subtitle1 = "Part 1 of 2  The evidence gap and experimental trial design"
subtitle2 = "Part 2 of 2  Governance, evaluation and policy use"
abstract1 = lines[3].strip()
keywords = lines[4].strip()
abstract2 = (
    "This second article develops the governance and decision process around a trial with marginal rejected applicants. "
    "It covers regulatory and consumer-protection duties, model recalibration, staged implementation, and interpretation "
    "of portfolio and customer outcomes. It also sets out how trial evidence can move into a validated underwriting policy "
    "through documented review, monitoring and controlled rollout."
)
transition2 = (
    "Part 1 defined the eligible marginal population, experimental facility, loss budget and statistical design. "
    "This part follows the evidence through customer safeguards, evaluation, model review and implementation."
)

def md_write(name, title, subtitle, abstract, body, include_transition=False):
    body = [x for x in body if x.strip() != "---"]
    md = ["# " + title, "*" + subtitle + "*", "Abstract", abstract, keywords]
    if include_transition:
        md += ["", transition2]
    md += [""] + body + ["", "References"] + references
    path = OUT / name
    path.write_text("\n".join(md).rstrip() + "\n", encoding="utf-8")
    return path

p1_title = title_base + " Part 1"
p2_title = title_base + " Part 2"
md1 = md_write("USING_RCTS_TO_EVALUATE_MARGINAL_REJECTED_APPLICANTS_KENYA_PART_1.md", p1_title, subtitle1, abstract1, p1_body)
md2 = md_write("USING_RCTS_TO_EVALUATE_MARGINAL_REJECTED_APPLICANTS_KENYA_PART_2.md", p2_title, subtitle2, abstract2, p2_body, True)

def set_font(run, name="Arial", size=10.5, bold=None, italic=None, color=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for key in ("ascii", "hAnsi", "cs", "eastAsia"):
        rfonts.set(qn("w:" + key), name)
    run.font.size = Pt(size)
    if bold is not None: run.bold = bold
    if italic is not None: run.italic = italic
    if color: run.font.color.rgb = RGBColor(*color)

def hyperlink(paragraph, text, url, size=10.5):
    part = paragraph.part
    rid = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), rid)
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    col = OxmlElement("w:color"); col.set(qn("w:val"), "1F5E91"); rpr.append(col)
    underline = OxmlElement("w:u"); underline.set(qn("w:val"), "single"); rpr.append(underline)
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), str(round(size*2))); rpr.append(sz)
    fonts = OxmlElement("w:rFonts"); fonts.set(qn("w:ascii"), "Arial"); fonts.set(qn("w:hAnsi"), "Arial"); rpr.append(fonts)
    r.append(rpr)
    t = OxmlElement("w:t"); t.text = text; r.append(t)
    h.append(r)
    paragraph._p.append(h)

def add_inline(paragraph, text, size=10.5):
    token_re = re.compile(r"(\[[^\]]+\]\([^)]+\)|\*\*[^*]+\*\*|(?<!\*)\*[^*]+\*(?!\*))")
    pos = 0
    for m in token_re.finditer(text):
        if m.start() > pos:
            run = paragraph.add_run(text[pos:m.start()]); set_font(run, size=size)
        tok = m.group(0)
        link = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", tok)
        if link:
            hyperlink(paragraph, link.group(1), link.group(2), size=size)
        elif tok.startswith("**"):
            run = paragraph.add_run(tok[2:-2]); set_font(run, size=size, bold=True)
        else:
            run = paragraph.add_run(tok[1:-1]); set_font(run, size=size, italic=True)
        pos = m.end()
    if pos < len(text):
        run = paragraph.add_run(text[pos:]); set_font(run, size=size)

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), fill); tcPr.append(shd)

def set_cell_margins(cell, top=90, start=100, bottom=90, end=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar"); tcPr.append(tcMar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tcMar.find(qn("w:" + m))
        if node is None:
            node = OxmlElement("w:" + m); tcMar.append(node)
        node.set(qn("w:w"), str(v)); node.set(qn("w:type"), "dxa")

def add_table(doc, rows):
    cleaned = []
    for row in rows:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if cells and all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells):
            continue
        cleaned.append(cells)
    if not cleaned: return
    ncols = max(map(len, cleaned))
    table = doc.add_table(rows=1, cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [1.05, 4.05, 1.90] if ncols == 3 else [7.0 / ncols] * ncols
    for ri, row in enumerate(cleaned):
        cells = table.rows[0].cells if ri == 0 else table.add_row().cells
        for ci in range(ncols):
            cell = cells[ci]
            cell.width = Inches(widths[ci])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            value = row[ci] if ci < len(row) else ""
            par = cell.paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            add_inline(par, value)
            for run in par.runs:
                set_font(run, size=8.7, bold=(ri == 0), color=(255,255,255) if ri == 0 else None)
            if ri == 0: shade(cell, "234E70")
            elif ri % 2 == 0: shade(cell, "F1F5F8")
    doc.add_paragraph()

def make_docx(mdpath, outpath):
    lines = mdpath.read_text(encoding="utf-8").splitlines()
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
    sec.top_margin = Inches(0.65); sec.bottom_margin = Inches(0.65)
    sec.left_margin = Inches(0.65); sec.right_margin = Inches(0.65)
    styles = doc.styles
    normal = styles["Normal"]; normal.font.name = "Arial"; normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(5); normal.paragraph_format.line_spacing = 1.08
    for stylename, size, color in [("Title",18,(20,36,58)),("Subtitle",11,(80,94,108)),("Heading 1",13,(28,62,92)),("Heading 2",11,(43,77,108)),("Heading 3",10.5,(43,77,108))]:
        st = styles[stylename]; st.font.name = "Arial"; st.font.size = Pt(size); st.font.color.rgb = RGBColor(*color)
        st.font.bold = stylename != "Subtitle"
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.space_before = Pt(9 if stylename.startswith("Heading") else 0)
        st.paragraph_format.space_after = Pt(4)
    body_width = 8.27 - 1.30
    max_img_h = 5.7
    inside_code = False
    in_table = False
    table_rows = []
    pending_caption = None
    title_done = False
    subtitle_done = False
    in_references = False
    for i, raw in enumerate(lines):
        line = raw.strip()
        if line.startswith(chr(96) * 3):
            inside_code = not inside_code
            continue
        if inside_code:
            code_line = raw.rstrip("\n\r")
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.18)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            rr = p.add_run(code_line)
            set_font(rr, name="Consolas", size=8.5, color=(38,50,56))
            ppr = p._p.get_or_add_pPr()
            shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "F3F6F8"); ppr.append(shd)
            continue
        if not line:
            if in_table:
                add_table(doc, table_rows); table_rows=[]; in_table=False
            continue
        if line == "---" or line == "IEEE referencing style":
            continue
        if line.startswith("|"):
            in_table=True; table_rows.append(line); continue
        elif in_table:
            add_table(doc, table_rows); table_rows=[]; in_table=False
        if line.startswith("![") and "](" in line:
            m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line)
            if not m: continue
            alt, rel = m.groups()
            img_path = (mdpath.parent / rel).resolve()
            if not img_path.exists():
                img_path = (ROOT / rel.replace("../","")).resolve()
            if not img_path.exists(): raise FileNotFoundError(img_path)
            with Image.open(img_path) as im: iw, ih = im.size
            scale = min(body_width / iw, max_img_h / ih)
            w, h = iw * scale, ih * scale
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(img_path), width=Inches(w), height=Inches(h))
            cap = pending_caption or alt
            c = doc.add_paragraph()
            c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            c.paragraph_format.space_after = Pt(8)
            rr = c.add_run(cap); set_font(rr, size=8.5, italic=True, color=(70,80,90))
            pending_caption = None
            continue
        if line.startswith("Figure ") and i + 1 < len(lines) and lines[i+1].strip().startswith("!["):
            pending_caption = line
            continue
        if title_done and not subtitle_done and line.startswith("*") and line.endswith("*"):
            p=doc.add_paragraph(style="Subtitle"); add_inline(p,line[1:-1]); subtitle_done=True; continue
        if line == "Abstract":
            doc.add_heading("Abstract", level=2); continue
        if line.startswith("Keywords:"):
            p=doc.add_paragraph()
            label, _, rest=line.partition(":")
            rr=p.add_run(label + ": "); set_font(rr,bold=True)
            add_inline(p, rest.strip()); continue
        if line == "References":
            doc.add_heading("References", level=1); in_references=True; continue
        if re.match(r"^\d+\.\d+\s+", line):
            doc.add_heading(line, level=2); continue
        if re.match(r"^\d+\.\s+", line):
            prefix, heading = line.split(". ",1)
            is_main = (int(prefix) in range(1,13)
                and (heading[:1].isupper() or prefix in ("10","11","12"))
                and not heading.lower().startswith(("separate ","use ","establish ")))
            if is_main:
                doc.add_heading(line, level=1); continue
            p=doc.add_paragraph(style="List Number"); add_inline(p, re.sub(r"^\d+\.\s+","",line)); continue
        if line.startswith("### "):
            doc.add_heading(line[4:], level=3); continue
        if line.startswith("## "):
            doc.add_heading(line[3:], level=2); continue
        if line.startswith("# "):
            p=doc.add_paragraph(style="Title"); add_inline(p,line[2:]); title_done=True; continue
        if line.startswith("- "):
            p=doc.add_paragraph(style="List Bullet"); add_inline(p,line[2:]); continue
        p=doc.add_paragraph()
        if in_references and re.match(r"^\[\d+\]", line):
            p.paragraph_format.space_after = Pt(1.5)
            p.paragraph_format.line_spacing = 1.0
            add_inline(p,line,size=8.7)
        else:
            add_inline(p,line)
    if in_table and table_rows: add_table(doc,table_rows)
    doc.core_properties.author = "Nevil Maloba"
    doc.core_properties.title = mdpath.stem.replace("_"," ")
    doc.save(outpath)

doc1 = OUT / "USING_RCTS_TO_EVALUATE_MARGINAL_REJECTED_APPLICANTS_KENYA_PART_1_UPDATED.docx"
doc2 = OUT / "USING_RCTS_TO_EVALUATE_MARGINAL_REJECTED_APPLICANTS_KENYA_PART_2_UPDATED.docx"
make_docx(md1, doc1)
make_docx(md2, doc2)
print("Part 1 files:", md1.name, doc1.name, "words", len(md1.read_text(encoding="utf-8").split()))
print("Part 2 files:", md2.name, doc2.name, "words", len(md2.read_text(encoding="utf-8").split()))


