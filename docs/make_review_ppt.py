"""Builds docs/Study_Buddy_AAT_Review.pptx from the department's final-presentation template.

docs/template/bmsce_final_template.pptx is the department deck (logo, footer, fonts and colours). The slides
follow the section order of the department's AAT presentation: Abstract, Introduction, Literature Survey,
Requirement Analysis and Specification, Design, Implementation, Testing and Validation, Results and
Discussion, Conclusion and the PO matrix. Slides that exist in the template are filled in; the others are
copies of its title-and-logo shell with shapes drawn in the template's own colours.

    python docs/make_review_ppt.py
"""
import copy
import json
import statistics
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

DOCS = Path(__file__).resolve().parent
TEMPLATE = DOCS / "template" / "bmsce_final_template.pptx"
FIGS = DOCS / "figures" / "review"
BENCH = DOCS / "figures" / "benchmark.json"
OUT = DOCS / "Study_Buddy_AAT_Review.pptx"
FONT = "Times New Roman"
MONO = "Courier New"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
P_NS = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
SVG_EXT = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
ASVG = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"

# the template's palette
BLUE, ORANGE, TEAL, INK, GREY = "2683C6", "D9731A", "42BA97", "335B74", "8A97A8"
TILE, TILE_BLUE, TILE_ORANGE, LINE = "F3F6F8", "EAF3FA", "FBEFE3", "D5DEE5"

# measured numbers, the same ones the report uses
bench = json.loads(BENCH.read_text(encoding="utf-8"))


def mean_s(route):
    return statistics.mean(r["total_ms"] for r in bench if r["route"] == route) / 1000


T_NOTES, T_BLOCK = mean_s("documents"), mean_s("blocked")
assert len(bench) == 11

prs = Presentation(str(TEMPLATE))
S = list(prs.slides)


# ---------------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------------
def shp(slide, name):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    raise KeyError(name)


def set_paras(sh, texts):
    """One string per paragraph; each keeps its first run's formatting."""
    paras = sh.text_frame.paragraphs
    for para, text in zip(paras, texts):
        runs = para.runs
        runs[0].text = text
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
    for para in paras[len(texts):]:
        para._p.getparent().remove(para._p)


def set_title(slide, text):
    runs = slide.shapes.title.text_frame.paragraphs[0].runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def remove_element(slide, el):
    """Remove a shape and drop the parts it pointed to (pictures, charts), so nothing is carried along unseen."""
    rids = {v for node in el.iter() for k, v in node.attrib.items() if k in (f"{R}id", f"{R}embed")}
    el.getparent().remove(el)
    for rid in rids:
        slide.part.drop_rel(rid)


def delete(slide, *names):
    for n in names:
        remove_element(slide, shp(slide, n)._element)


def clear_body(slide):
    """Remove everything except the title, logo and footer placeholders."""
    for sh in list(slide.shapes):
        if sh.name in {"Title 1", "Graphic 4"} or sh.is_placeholder:
            continue
        remove_element(slide, sh._element)


def picture(slide, name, left, top, width):
    """Vector SVG with a 400-dpi PNG fallback, sized to `width` at the figure's own aspect ratio."""
    from PIL import Image
    png = FIGS / f"{name}.png"
    with Image.open(png) as im:
        w, h = im.size
    pic = slide.shapes.add_picture(str(png), Inches(left), Inches(top), Inches(width), Inches(width * h / w))
    svg = Part(PackURI(f"/ppt/media/{name}.svg"), "image/svg+xml", slide.part.package,
               (FIGS / f"{name}.svg").read_bytes())
    rid = slide.part.relate_to(svg, RT.IMAGE)
    blip = pic._element.find(f".//{A}blip")
    ext_lst = blip.makeelement(f"{A}extLst", {})
    ext = ext_lst.makeelement(f"{A}ext", {"uri": SVG_EXT})
    ext.append(ext.makeelement(f"{{{ASVG}}}svgBlip", {f"{R}embed": rid}))
    ext_lst.append(ext)
    blip.append(ext_lst)
    pic.name = f"{name} figure"
    return pic


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def rgb(hex_):
    return RGBColor.from_string(hex_)


def box(slide, x, y, w, h, fill=None, line=None, line_w=1.0, adj=None, kind=MSO_SHAPE.ROUNDED_RECTANGLE, name=None):
    """A plain shape: explicit fill and line, no theme shadow."""
    sp = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    style = sp._element.find(f"{P_NS}style")
    if style is not None:
        sp._element.remove(style)
    if fill:
        sp.fill.solid()
        sp.fill.fore_color.rgb = rgb(fill)
    else:
        sp.fill.background()
    if line:
        sp.line.color.rgb = rgb(line)
        sp.line.width = Pt(line_w)
    else:
        sp.line.fill.background()
    if adj is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        sp.adjustments[0] = adj
    if name:
        sp.name = name
    return sp


def write(tf, paras, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, font=FONT, bullet=False, after=4):
    """Fill a text frame. paras: strings, with **bold** spans, or (string, {option overrides})."""
    tf.word_wrap = True
    first = True
    for item in paras:
        text, opt = (item, {}) if isinstance(item, str) else item
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = opt.get("align", align)
        p.space_after = Pt(opt.get("after", after))
        if opt.get("bullet", bullet):
            ppr = p._p.get_or_add_pPr()
            ppr.set("marL", "228600")
            ppr.set("indent", "-228600")
            ppr.append(ppr.makeelement(f"{A}buFont", {"typeface": "Arial"}))
            ppr.append(ppr.makeelement(f"{A}buChar", {"char": "•"}))
        for i, chunk in enumerate(text.split("**")):
            if not chunk:
                continue
            r = p.add_run()
            r.text = chunk
            f = r.font
            f.name = opt.get("font", font)
            f.size = Pt(opt.get("size", size))
            f.bold = (i % 2 == 1) or opt.get("bold", bold)
            f.color.rgb = rgb(opt.get("color", color))


def label(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, margin=0.05, **kw):
    """A text box."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = anchor
    write(tf, paras, **kw)
    return tb


def pill(slide, x, y, w, h, text, fill, size=20):
    sp = box(slide, x, y, w, h, fill=fill, adj=0.3)
    sp.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    write(sp.text_frame, [text], size=size, color="FFFFFF", bold=True, align=PP_ALIGN.CENTER)
    return sp


def chip(slide, x, y, w, h, text, color, size=14):
    sp = box(slide, x, y, w, h, fill="FFFFFF", line=color, adj=0.4)
    sp.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    write(sp.text_frame, [text], size=size, color=INK, align=PP_ALIGN.CENTER)
    return sp


def card(slide, x, y, w, h, head, color, lines, size=15, head_size=20, bullet=True):
    """A grey card with a coloured header pill and a bulleted list."""
    box(slide, x, y, w, h, fill=TILE, adj=0.04)
    pill(slide, x + 0.2, y + 0.18, w - 0.4, 0.55, head, color, head_size)
    label(slide, x + 0.25, y + 0.9, w - 0.5, h - 1.05, lines, size=size, bullet=bullet, after=6)


def _cell_border(cell, color=LINE, width=9525):
    tc_pr = cell._tc.get_or_add_tcPr()
    for tag in ("lnL", "lnR", "lnT", "lnB"):
        old = tc_pr.find(f"{A}{tag}")
        if old is not None:
            tc_pr.remove(old)
        ln = tc_pr.makeelement(f"{A}{tag}", {"w": str(width), "cap": "flat", "cmpd": "sng", "algn": "ctr"})
        fill = ln.makeelement(f"{A}solidFill", {})
        fill.append(fill.makeelement(f"{A}srgbClr", {"val": color}))
        ln.append(fill)
        tc_pr.insert(0, ln) if False else tc_pr.append(ln)
    # the border elements must come before the fill in tcPr
    for child in list(tc_pr):
        if child.tag in (f"{A}solidFill", f"{A}noFill"):
            tc_pr.remove(child)
            tc_pr.append(child)


def table(slide, x, y, widths, header, rows, size=13, row_h=0.42, head_fill=BLUE):
    """A table in the template's colours: blue header, light-blue banding, thin grey borders."""
    shape = slide.shapes.add_table(len(rows) + 1, len(widths), Inches(x), Inches(y), Inches(sum(widths)),
                                   Inches(row_h * (len(rows) + 1)))
    tbl = shape.table
    tbl.first_row = True
    tbl.horz_banding = False
    for i, w in enumerate(widths):
        tbl.columns[i].width = Inches(w)
    for r_i, values in enumerate([header] + rows):
        tbl.rows[r_i].height = Inches(0.5 if r_i == 0 else row_h)
        for c_i, val in enumerate(values):
            cell = tbl.cell(r_i, c_i)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(head_fill if r_i == 0 else (TILE_BLUE if r_i % 2 else "FFFFFF"))
            cell.text_frame.word_wrap = True
            write(cell.text_frame, [str(val)], size=size, color="FFFFFF" if r_i == 0 else INK, bold=r_i == 0,
                  after=0)
            _cell_border(cell)
    return shape


def new_slide_like(template_slide):
    """A new slide with the template's title, logo and footer placeholders (copied from `template_slide`)."""
    new = prs.slides.add_slide(template_slide.slide_layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    for sh in template_slide.shapes:
        if not (sh.is_placeholder or sh.name == "Graphic 4"):
            continue
        el = copy.deepcopy(sh._element)
        for node in el.iter():
            for key, val in list(node.attrib.items()):
                if key in (f"{R}embed", f"{R}id"):
                    target = template_slide.part.related_part(val)
                    node.set(key, new.part.relate_to(target, RT.IMAGE))
        new.shapes._spTree.append(el)
    return new


# Footer date: the template's automatic date field (it shows the day the deck is opened); kept as is.

# Shell for the new slides, copied before the template's slide is edited
shell = S[4]
lit, req, logic, test, pos = (new_slide_like(shell) for _ in range(5))

# ---------------------------------------------------------------------------------------------
# 1 Title
# ---------------------------------------------------------------------------------------------
s = S[0]
runs = s.shapes.title.text_frame.paragraphs[0].runs
runs[3].text = "Agentic AI (26CD7PEAAI) – AAT Final Presentation on"
runs[4].text = "Study Buddy: An Agentic RAG Study Assistant using LangChain and LangGraph"
set_paras(shp(s, "Team name 1"), ["Vivek Boora"])
set_paras(shp(s, "Team USN 1"), ["1BM23AD073"])
set_paras(shp(s, "Team name 2"), ["Nitin"])
set_paras(shp(s, "Team USN 2"), ["1BM24AD404"])
delete(s, "Team name 3", "Team USN 3")
set_paras(shp(s, "Guide"), ["Dr. Seemanthini K", "Associate Professor & Head", "Dept of AI & DS"])
notes(s, "Introduce the team, the course (Agentic AI, 26CD7PEAAI) and the project: Study Buddy, an AI study assistant "
         "that answers from a student's own notes, built with LangChain and LangGraph.")

# ---------------------------------------------------------------------------------------------
# 2 Table of contents (order of the report)
# ---------------------------------------------------------------------------------------------
s = S[1]
items = ["Abstract", "Introduction", "Literature Survey", "Requirement Analysis and Specification", "Design",
         "Implementation", "Testing and Validation", "Results and Discussion", "Conclusion", "POs mapping matrix"]
ovals = ["Oval 9", "Oval 12", "Oval 15", "Oval 18", "Oval 21", "Oval 24", "Oval 27", "Oval 30", "Oval 33", "Oval 36"]
for i, text in enumerate(items):
    set_paras(shp(s, ovals[i]), [str(i + 1)])          # agenda order 1-10 (not slide numbers)
    set_paras(shp(s, f"TOC item {i + 1}"), [text])
delete(s, "TextBox 38")                                   # "Circle shows the slide number"
notes(s, "Follow the order of the report: abstract, introduction, literature survey, requirements, design, "
         "implementation, testing, results, conclusion and the PO mapping.")

# ---------------------------------------------------------------------------------------------
# 3 Abstract
# ---------------------------------------------------------------------------------------------
s = S[2]
set_paras(shp(s, "Rounded Rectangle 8"), ["What it is"])
set_paras(shp(s, "Rounded Rectangle 10"), ["How it works"])
set_paras(shp(s, "Rounded Rectangle 12"), ["What it delivers"])
set_paras(shp(s, "Rounded Rectangle 13"), ["Upload your notes"])
set_paras(shp(s, "Rounded Rectangle 14"), ["Ask in a chat"])
set_paras(shp(s, "Rounded Rectangle 15"), ["Get cited answers"])
set_paras(shp(s, "TextBox 16"), ["PDF, DOCX, TXT, plus the shared syllabus"])
set_paras(shp(s, "Rounded Rectangle 17"), ["LangGraph", "4 agents, 8 nodes"])
set_paras(shp(s, "Rounded Rectangle 18"), ["LangChain + Groq", "LCEL chains, gpt-oss models"])
set_paras(shp(s, "Rounded Rectangle 19"), ["ChromaDB + MiniLM retrieval"])
set_paras(shp(s, "TextBox 20"), [f"≈ {T_NOTES:.1f} s"])
set_paras(shp(s, "TextBox 21"), ["answer from notes, with page citations"])
set_paras(shp(s, "TextBox 22"), ["< 1 s"])
set_paras(shp(s, "TextBox 23"), ["to decline an off-topic or harmful request"])
set_paras(shp(s, "TextBox 24"), ["Every answer shows its sources and the path it took through the graph."])
notes(s, "One-minute summary. Students upload notes and ask questions; a LangGraph workflow of four agents answers "
         f"from those notes with citations, in about {T_NOTES:.1f} seconds, and declines off-topic or harmful "
         "requests in under a second.")

# ---------------------------------------------------------------------------------------------
# 4 Introduction
# ---------------------------------------------------------------------------------------------
s = S[3]
set_title(s, "Introduction")
set_paras(shp(s, "TextBox 7"), ["Problem students face"])
set_paras(shp(s, "TextBox 8"), ["Our objective that addresses it"])
rows = [("Help isn't available when a doubt hits", "Answer any time from the student's own notes (RAG)"),
        ("Web search isn't aligned to the syllabus", "Per-student notes plus a shared syllabus Library"),
        ("Chatbots give no source and may hallucinate", "Page-level [S#] citations on every grounded answer"),
        ("One opaque prompt, same answer for everyone", "LangGraph agents, a live step trace and five learning modes")]
for (left, right), (a, b) in zip(rows, [("Rounded Rectangle 9", "Rounded Rectangle 10"),
                                        ("Rounded Rectangle 12", "Rounded Rectangle 13"),
                                        ("Rounded Rectangle 15", "Rounded Rectangle 16"),
                                        ("Rounded Rectangle 18", "Rounded Rectangle 19")]):
    set_paras(shp(s, a), [left])
    set_paras(shp(s, b), [right])
set_paras(shp(s, "TextBox 21"), ["Goal: a study assistant that answers from a student's own material and cites its "
                                 "sources.   SDGs: 4, 9 and 10."])
notes(s, "Each problem on the left maps to the objective on the right that solves it. The project supports SDG 4 "
         "(primary), SDG 9 and SDG 10.")

# ---------------------------------------------------------------------------------------------
# 5 Literature survey
# ---------------------------------------------------------------------------------------------
set_title(lit, "Literature Survey")
label(lit, 0.65, 1.4, 12.0, 0.7,
      ["Gap: no study tool combines private per-student RAG, a bounded agent workflow, an intent-based "
       "guardrail and checked quizzes."], size=17, bold=True, color=BLUE)
table(lit, 0.65, 2.2, [3.0, 2.9, 2.9, 3.3],
      ["Work (venue, year)", "Technique", "Limitation", "Gap addressed by Study Buddy"],
      [["Lewis et al. (NeurIPS 2020)", "Dense Wikipedia index plus a seq2seq generator",
        "Open-domain QA; no private per-user collections", "Per-student RAG with a shared syllabus"],
       ["Asai et al., Self-RAG (arXiv 2023)", "Adaptive retrieval with reflection tokens",
        "Requires training a model", "Prompt-level checks on a hosted model"],
       ["Yao et al., ReAct (ICLR 2023)", "Interleaved reasoning and acting", "The model chooses the path",
        "Fixed, inspectable graph"],
       ["Wu et al., AutoGen (arXiv 2023)", "Multi-agent conversation", "Conversation-driven control flow",
        "Explicit StateGraph with conditional edges"],
       ["Rebedea et al., NeMo Guardrails (EMNLP Demos 2023)", "Programmable rails", "Rails written by hand",
        "LLM intent classifier, in context"],
       ["Zheng et al., LLM-as-a-judge (NeurIPS D&B 2023)", "LLMs judge LLM output", "Judges have biases",
        "Quiz-checking pass, with its limits stated"]],
      size=13, row_h=0.62)
notes(lit, "Six representative works from the survey in Chapter 2 of the report: RAG, adaptive RAG, agent frameworks, "
           "guardrails and LLM judges. Each row ends in the gap Study Buddy addresses. Full list of ten works and "
           "references is in the report.")

# ---------------------------------------------------------------------------------------------
# 6 Requirement analysis and specification
# ---------------------------------------------------------------------------------------------
set_title(req, "Requirement Analysis and Specification")
card(req, 0.65, 1.5, 3.85, 4.7, "Functional", BLUE,
     ["R1  Upload PDF, DOCX and TXT notes", "R2  Answers with [S#] citations", "R3  Five learning modes",
      "R4  Follow-up questions with memory", "R5  Guardrail declines off-topic and harmful requests",
      "R6  Quizzes with an answer key, checked"], size=15)
card(req, 4.75, 1.5, 3.85, 4.7, "Non-functional", ORANGE,
     ["Private collection per student; syllabus Library is read-only", f"Answer from notes in about {T_NOTES:.0f} s",
      "SQLite fallback for chat history; pattern fallback for the guardrail",
      "Keys and URLs in a local .env file, never committed", "Offline tests with a fake model"], size=15)
card(req, 8.85, 1.5, 3.85, 4.7, "Hardware, software, cost", TEAL,
     ["Laptop with an internet connection", "Python 3.10, Node.js, a web browser",
      "MongoDB optional (SQLite is used otherwise)", "Groq API key for the hosted models",
      "No hardware or software purchase"], size=15)
notes(req, "Seven functional and six non-functional requirements, listed in Tables 3.1 and 3.2 of the report, "
           "plus the hardware, software and cost tables. The risk matrix is Table 3.6.")

# ---------------------------------------------------------------------------------------------
# 7 Design (architecture) and 8 Implementation (workflow)
# ---------------------------------------------------------------------------------------------
s = S[4]
set_title(s, "Design")
clear_body(s)
picture(s, "architecture", 0.9, 1.5, 11.5)
for i, (name, color) in enumerate([("LangGraph", BLUE), ("LangChain", ORANGE), ("Groq", TEAL), ("ChromaDB", BLUE),
                                   ("FastAPI", ORANGE), ("React", TEAL), ("MiniLM", BLUE)]):
    chip(s, 0.95 + i * 1.7, 6.2, 1.55, 0.45, name, color)
notes(s, "React dashboard to FastAPI to the LangGraph workflow; ChromaDB holds each student's notes and the shared "
         "syllabus. The chips list the tools. The design is described in Chapter 4 of the report.")

s = S[5]
set_title(s, "Implementation: LangGraph workflow")
clear_body(s)
picture(s, "workflow", 0.95, 1.5, 11.5)
notes(s, "Every question is one run through this StateGraph; dashed edges are conditional. The times are measured "
         "medians from 11 real questions.")

# ---------------------------------------------------------------------------------------------
# 9 Implementation: guardrail and quiz logic
# ---------------------------------------------------------------------------------------------
set_title(logic, "Implementation: guardrail and quiz logic")
box(logic, 0.65, 1.5, 6.6, 5.2, fill=TILE, adj=0.03)
label(logic, 0.85, 1.6, 6.3, 0.45, ["Guardrail decision, per message"], size=17, bold=True, color=BLUE)
code = ["c <- LLM_classify(message, history)", "if the classifier fails:", "    c <- pattern_fallback(message)", "",
        "study        -> retrieve, rerank, answer", "smalltalk    -> short friendly reply",
        "off_topic    -> one polite sentence", "harmful      -> refuse", "prompt_inject -> refuse",
        "self_harm    -> fixed text, Tele-MANAS", "", "if mode = quiz:", "    quiz    <- LLM(prompt, notes)",
        "    checked <- LLM_check(quiz)  # 15 s limit", "    return checked, or quiz if it fails"]
label(logic, 0.85, 2.1, 6.3, 4.5, [(ln, {"font": MONO, "after": 0}) for ln in code], size=13)
card(logic, 7.5, 1.5, 5.2, 5.2, "Why it works", ORANGE,
     ["**Intent, not keywords:** the classifier sees the conversation, so a follow-up is still a study question",
      "**Safe fallbacks:** pattern rules if the model is down; fixed supportive text for self-harm",
      "**Checked quizzes:** a second call re-solves each question and fixes wrong keys",
      "**Never blocks:** if the check is slow, the original quiz is shown"], size=14, head_size=20)
notes(logic, "Left: the decision logic as pseudocode (Pseudocode 5.2 and 5.3 in the report). Right: why it is built "
             "this way. The guardrail is an LLM classifier, not a keyword list; the quiz check has a 15 second limit "
             "and falls back to the original quiz.")

# ---------------------------------------------------------------------------------------------
# 10 Testing and validation
# ---------------------------------------------------------------------------------------------
set_title(test, "Testing and Validation")
table(test, 0.65, 1.55, [1.9, 3.7, 2.4],
      ["Test", "What it covers", "Result"],
      [["Offline unit tests", "Guardrail, typo fixes, reranker, graph routes, quiz check (fake model)", "12 of 12 pass"],
       ["Latency benchmark", "11 real questions streamed through the API", f"{T_NOTES:.2f} s from notes"],
       ["Guardrail checks", "Study questions, off-topic, harmful and injection requests",
        "Answered or declined as intended"],
       ["Quiz checks", "Module and unit quizzes", "0 of 20 asked “which module”"]],
      size=14, row_h=0.95)
card(test, 8.95, 1.55, 3.75, 5.0, "Threats to validity", ORANGE,
     ["Only 11 questions, one run each", "Times depend on the network and model load",
      "The quiz check is the same kind of model, so it can miss errors", "Quizzes took 9 to 29 s with the check"],
     size=14, head_size=18)
notes(test, "Two kinds of tests: 12 offline unit tests with a fake model, and a benchmark of 11 real questions. "
            "Manual checks covered the guardrail and the quizzes. Be open about the limits on the right.")

# ---------------------------------------------------------------------------------------------
# 11 Results and discussion
# ---------------------------------------------------------------------------------------------
s = S[8]
set_title(s, "Results and Discussion")
delete(s, "Fronts figure", "Hypervolume chart")
picture(s, "results", 1.4, 1.35, 10.5)
label(s, 0.65, 4.7, 12.1, 0.4,
      ["Declined requests stop at the guardrail; the quiz check makes quizzes slower than answers."],
      size=15, color=GREY, align=PP_ALIGN.CENTER)
set_paras(shp(s, "TextBox 10"), [f"{T_NOTES:.2f} s"])
set_paras(shp(s, "TextBox 11"), ["average answer from notes, retrieval + LLM"])
set_paras(shp(s, "TextBox 13"), [f"{T_BLOCK:.2f} s"])
set_paras(shp(s, "TextBox 14"), ["LLM guardrail declines off-topic or harmful requests"])
set_paras(shp(s, "TextBox 16"), ["12 / 12"])
set_paras(shp(s, "TextBox 17"), ["offline tests pass: guardrail, reranker, routing, quiz check"])
notes(s, "Measured on eleven real questions streamed through the API (docs/figures/run_benchmark.py). Discussion: "
         "grounding with citations lets a student verify an answer; the guardrail costs about half a second; quizzes "
         "take longer because of the checking pass, and that check can still miss errors.")

# ---------------------------------------------------------------------------------------------
# 12 Conclusion
# ---------------------------------------------------------------------------------------------
s = S[10]
for head_box, head, body_box, body in [
        ("TextBox 9", "Grounded answers", "TextBox 10", "From the student's notes and syllabus, with page citations"),
        ("TextBox 13", "Agentic workflow", "TextBox 14", "Four agents in one LangGraph StateGraph, every step visible"),
        ("TextBox 17", "Safe and on task", "TextBox 18", "An LLM guardrail declines off-topic and harmful requests")]:
    set_paras(shp(s, head_box), [head])
    set_paras(shp(s, body_box), [body])
for name, text in zip(["Rounded Rectangle 20", "Rounded Rectangle 21", "Rounded Rectangle 22", "Rounded Rectangle 23"],
                      ["OCR for scanned notes", "Voice input", "Flashcards from notes", "Instructor dashboard"]):
    set_paras(shp(s, name), [text])
notes(s, "Three takeaways and the future scope; thank the panel and invite questions.")

# ---------------------------------------------------------------------------------------------
# 13 Program outcomes
# ---------------------------------------------------------------------------------------------
set_title(pos, "Program Outcomes Attained")
table(pos, 0.65, 1.4, [3.6, 1.0, 7.5],
      ["PO", "Level", "Justification (short)"],
      [["PO1 Engineering knowledge", "2", "RAG, embeddings, vector search and LLM agents applied"],
       ["PO2 Problem analysis", "3", "Gaps in existing study help mapped to design choices"],
       ["PO3 Design of solutions", "3", "Eight-node StateGraph, guardrail, quiz check and dashboard"],
       ["PO4 Investigations", "2", "Latency measured per route and node; behaviour checked"],
       ["PO5 Tool usage", "3", "LangChain, LangGraph, ChromaDB, FastAPI, React, Groq, pytest"],
       ["PO6 Engineer and the world", "2", "Supports SDG 4, 9 and 10"],
       ["PO7 Ethics", "2", "Guardrail, cited answers, isolated student data"],
       ["PO8 Teamwork", "2", "Two-member team; division of work in the report"],
       ["PO9 Communication", "3", "Technical report and presentation"],
       ["PO10 Project management", "2", "Work in phases; version control; no purchase"],
       ["PO11 Life-long learning", "3", "Self-learned LangChain, LangGraph, RAG and prompt design"]],
      size=13, row_h=0.4)
label(pos, 0.65, 6.3, 12.1, 0.4, ["PSO1: 3    PSO2: 2    PSO3: 3   (levels: 3 high, 2 medium, 1 low; the authors' own assessment)"],
      size=14, color=GREY)
notes(pos, "Levels and justifications are the authors' own assessment, as in the report (POs attained with "
           "justification, with the three PSOs).")

# ---------------------------------------------------------------------------------------------
# Final slide order; drop the template slides that have no counterpart
# ---------------------------------------------------------------------------------------------
order = [S[0], S[1], S[2], S[3], lit, req, S[4], S[5], logic, test, S[8], S[10], pos]
dropped = [S[6], S[7], S[9]]
lst = prs.slides._sldIdLst
by_id = {sl.slide_id: el for sl, el in zip(prs.slides, list(lst))}
order_ids = [sl.slide_id for sl in order]       # looked up now: a slide that is out of the list has no id
dropped_ids = [sl.slide_id for sl in dropped]
for el in list(lst):
    lst.remove(el)
for sid in order_ids:
    lst.append(by_id[sid])
for sid in dropped_ids:
    prs.part.drop_rel(by_id[sid].get(f"{R}id"))

# Times New Roman on every run (the theme fonts already are); the pseudocode keeps its monospaced font
for slide in order:
    for sh in slide.shapes:
        if sh.has_text_frame:
            for para in sh.text_frame.paragraphs:
                for r in para.runs:
                    if r.font.name != MONO:
                        r.font.name = FONT
        if sh.has_table:
            for row in sh.table.rows:
                for cell in row.cells:
                    for para in cell.text_frame.paragraphs:
                        for r in para.runs:
                            r.font.name = FONT

prs.core_properties.title = "Study Buddy: An Agentic RAG Study Assistant using LangChain and LangGraph"
prs.core_properties.author = "Vivek Boora, Nitin"
prs.core_properties.last_modified_by = "Vivek Boora, Nitin"
prs.save(OUT)


def refresh_slide_title_index(path, titles):
    """docProps/app.xml keeps an index of slide titles; the template's (old project's) titles are replaced."""
    import os
    import re
    import shutil
    import tempfile
    import zipfile
    from xml.sax.saxutils import escape

    with zipfile.ZipFile(path) as zin:
        items = {n: zin.read(n) for n in zin.namelist()}
    app = items["docProps/app.xml"].decode("utf8")
    pairs = re.findall(r"<vt:lpstr>([^<]*)</vt:lpstr>\s*</vt:variant>\s*<vt:variant>\s*<vt:i4>(\d+)</vt:i4>", app)
    counts = {name: int(n) for name, n in pairs}
    if "Slide Titles" in counts:
        parts = re.findall(r"<vt:lpstr>[^<]*</vt:lpstr>", app.split("<TitlesOfParts>")[1])
        before = sum(v for k, v in counts.items() if k != "Slide Titles" and list(counts).index(k) < list(counts).index("Slide Titles"))
        old_n = counts["Slide Titles"]
        new_parts = parts[:before] + [f"<vt:lpstr>{escape(t)}</vt:lpstr>" for t in titles] + parts[before + old_n:]
        app = re.sub(r"(<vt:lpstr>Slide Titles</vt:lpstr>\s*</vt:variant>\s*<vt:variant>\s*<vt:i4>)\d+",
                     rf"\g<1>{len(titles)}", app)
        app = re.sub(r"<TitlesOfParts>.*</TitlesOfParts>",
                     f'<TitlesOfParts><vt:vector size="{len(new_parts)}" baseType="lpstr">{"".join(new_parts)}'
                     "</vt:vector></TitlesOfParts>", app, flags=re.S)
        items["docProps/app.xml"] = app.encode("utf8")
        fd, tmp_name = tempfile.mkstemp(suffix=".pptx")
        os.close(fd)
        tmp = Path(tmp_name)
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for n, data in items.items():
                zout.writestr(n, data)
        shutil.move(str(tmp), path)


refresh_slide_title_index(OUT, ["Study Buddy"] + [sl.shapes.title.text_frame.text.strip() for sl in order[1:]])
print("saved", OUT, len(order), "slides")
