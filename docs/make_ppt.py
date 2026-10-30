"""Builds docs/Study_Buddy_AAT_Presentation.pptx   —   python docs/make_ppt.py"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

DOCS = Path(__file__).resolve().parent
OUT = DOCS / "Study_Buddy_AAT_Presentation.pptx"

INK = RGBColor(0x1B, 0x1A, 0x3A)      # dark background
INDIGO = RGBColor(0x4F, 0x46, 0xE5)   # dominant brand colour
VIOLET = RGBColor(0x7C, 0x3A, 0xED)
LAV = RGBColor(0xEE, 0xF0, 0xFF)      # card tint
MINT = RGBColor(0x10, 0xB9, 0x81)     # accent
TEXT = RGBColor(0x1F, 0x23, 0x33)
MUTED = RGBColor(0x5B, 0x60, 0x75)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT = RGBColor(0xC7, 0xC9, 0xF5)
HEAD, BODY = "Cambria", "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W = 13.333


def bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def text(slide, x, y, w, h, content, size=16, color=TEXT, bold=False, font=BODY, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, italic=False, spacing=1.1, name=None):
    """content: str, or list of str / (str, dict) paragraphs. '**x**' marks bold spans."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    paras = content if isinstance(content, list) else [content]
    for i, item in enumerate(paras):
        opts = {}
        if isinstance(item, tuple):
            item, opts = item
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = opts.get("align", align)
        p.line_spacing = spacing
        p.space_after = Pt(opts.get("after", 4))
        for j, chunk in enumerate(item.split("**")):
            if not chunk:
                continue
            r = p.add_run()
            r.text = chunk
            f = r.font
            f.name = opts.get("font", font)
            f.size = Pt(opts.get("size", size))
            f.bold = opts.get("bold", bold) or j % 2 == 1
            f.italic = opts.get("italic", italic)
            f.color.rgb = opts.get("color", color)
    return tb


def bullets(slide, x, y, w, h, items, size=16, color=TEXT, gap=8):
    tb = text(slide, x, y, w, h, [(it, {"after": gap}) for it in items], size=size, color=color)
    for p in tb.text_frame.paragraphs:
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.28)))
        pPr.set("indent", str(-Inches(0.28)))
        bu = pPr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}buChar", {"char": "•"})
        clr = pPr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}buClr", {})
        srgb = clr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}srgbClr", {"val": "4F46E5"})
        clr.append(srgb)
        pPr.append(clr)
        pPr.append(bu)
    return tb


def card(slide, x, y, w, h, fill=LAV, line=None, radius=0.08, name=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = radius
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def badge(slide, x, y, label, d=0.62, fill=INDIGO, color=WHITE, size=18):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    c.fill.solid()
    c.fill.fore_color.rgb = fill
    c.line.fill.background()
    c.shadow.inherit = False
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.name = BODY
    r.font.color.rgb = color
    return c


def title(slide, t, sub=None, dark=False):
    text(slide, 0.6, 0.42, 12.1, 0.8, t, size=36, bold=True, font=HEAD, color=WHITE if dark else INK,
         name="Title")
    if sub:
        text(slide, 0.62, 1.18, 12.1, 0.45, sub, size=16, color=SOFT if dark else MUTED, italic=True)


def footer(slide, n, dark=False):
    c = SOFT if dark else MUTED
    text(slide, 0.6, 7.0, 6, 0.3, "Study Buddy · LangChain + LangGraph", size=10, color=c)
    text(slide, W - 1.6, 7.0, 1.0, 0.3, str(n), size=10, color=c, align=PP_ALIGN.RIGHT)


def content_slide(t, sub=None, notes=None):
    s = prs.slides.add_slide(BLANK)
    bg(s, WHITE)
    title(s, t, sub)
    footer(s, len(prs.slides))
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


# 1. Title ------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
bg(s, INK)
text(s, 0.8, 0.7, 8, 0.4, "ALTERNATIVE ASSESSMENT TOOL (AAT) · [COURSE NAME] ([COURSE CODE])", size=13,
     color=SOFT, bold=True)
text(s, 0.8, 1.7, 8.2, 1.3, "Study Buddy", size=66, bold=True, font=HEAD, color=WHITE)
text(s, 0.8, 3.0, 7.6, 1.1, "An agentic RAG study assistant built with LangChain and LangGraph",
     size=24, color=SOFT, font=HEAD, italic=True)
text(s, 0.8, 4.6, 7.5, 1.6, [
    ("Presented by", {"color": SOFT, "size": 13, "bold": True}),
    "[Student Name 1] – [USN 1]   ·   [Student Name 2] – [USN 2]   ·   [Student Name 3] – [USN 3]",
    ("Guide: [Guide Name], [Designation]  |  Department of [Department Name], [College Name]",
     {"color": SOFT, "size": 14}),
], size=15, color=WHITE, spacing=1.2)
# right-hand motif: stack of agent badges
for i, (lbl, nm, col) in enumerate([("P", "Personalization", INDIGO), ("G", "Guardrail", VIOLET),
                                     ("R", "Reranker", MINT), ("A", "Academic", INDIGO)]):
    y = 1.5 + i * 1.15
    card(s, 9.4, y, 3.2, 0.9, fill=RGBColor(0x2A, 0x29, 0x55), radius=0.25)
    badge(s, 9.55, y + 0.14, lbl, fill=col)
    text(s, 10.35, y + 0.2, 2.2, 0.5, f"{nm} Agent", size=16, color=WHITE, bold=True)
text(s, 9.4, 6.15, 3.2, 0.4, "4 agents · 1 LangGraph StateGraph", size=12, color=SOFT, align=PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = ("Introduce the team and the project: Study Buddy, an AI study assistant "
                                       "that answers from the student's own notes using LangChain and LangGraph.")

# 2. Problem statement -------------------------------------------------
s = content_slide("Problem Statement", "Why students need a grounded, personal study assistant",
                  "Explain the three pain points, then read the problem statement.")
pains = [("Help isn't always available", "Faculty and peers have limited time — especially the night before an exam."),
         ("Web search is generic", "Results rarely match the syllabus, notation or expected depth of the course."),
         ("Chatbots aren't grounded", "Fluent answers with no sources, possible hallucinations, and the same explanation for everyone.")]
for i, (h, d) in enumerate(pains):
    x = 0.6 + i * 4.1
    card(s, x, 1.9, 3.8, 2.35)
    badge(s, x + 0.3, 2.15, str(i + 1))
    text(s, x + 0.3, 2.9, 3.3, 0.5, h, size=18, bold=True, color=INK)
    text(s, x + 0.3, 3.4, 3.3, 0.85, d, size=14, color=MUTED)
card(s, 0.6, 4.6, 12.1, 2.1, fill=INK, radius=0.06)
text(s, 0.95, 4.8, 11.4, 1.8, [
    ("PROBLEM STATEMENT", {"size": 12, "bold": True, "color": SOFT}),
    ("Build an AI study assistant that answers from the student's own uploaded material, cites the exact "
     "source and page, adapts explanations to the learner, remembers the conversation and refuses harmful "
     "requests — using an agentic workflow built with LangChain and LangGraph.", {"size": 18, "color": WHITE}),
], spacing=1.2)

# 3. Abstract ------------------------------------------------------------
s = content_slide("Abstract", "Multi-agent Retrieval-Augmented Generation for students",
                  "Walk through the pipeline in one breath: upload, index, ask, route, answer with citations.")
bullets(s, 0.6, 1.85, 7.4, 4.9, [
    "Students open the dashboard (no sign-in) and drop in notes (**PDF, DOCX, TXT, MD**).",
    "LangChain loaders + text splitter → **MiniLM embeddings** → a private **ChromaDB** collection per student.",
    "Every question runs through a **LangGraph StateGraph** of four agents: personalization, guardrail, reranker and academic.",
    "Conditional edges route to small talk, a **grounded answer with [S1] citations**, or a labelled general-knowledge answer.",
    "Per-chat memory via a **SQLite checkpointer**; chat history in **MongoDB** with SQLite fallback.",
    "Delivered as a **FastAPI** backend and a **React** dashboard with linked citations.",
], size=16)
for i, (num, lbl) in enumerate([("4", "cooperating agents"), ("5", "learning modes"), ("2–6 s", "typical answer time")]):
    y = 1.85 + i * 1.6
    card(s, 8.6, y, 4.1, 1.35)
    text(s, 8.8, y + 0.12, 3.7, 0.75, num, size=40, bold=True, color=INDIGO, font=HEAD)
    text(s, 8.8, y + 0.85, 3.7, 0.4, lbl, size=14, color=MUTED)

# 4. Objectives ------------------------------------------------------------
s = content_slide("Objectives", notes="Eight objectives; emphasise grounding, LangGraph orchestration and citations.")
objs = [("Grounded answers", "RAG over the student's own notes"),
        ("Agent orchestration", "Specialised agents as LangGraph nodes"),
        ("Verifiable output", "File- and page-level citations"),
        ("Personalisation", "Standard, Easy, Exam, 3-Level, Quiz"),
        ("Conversation memory", "Follow-ups via checkpointer + query rewriting"),
        ("Student safety", "Block harm, never block study topics"),
        ("Privacy", "Isolated vectors and history per student"),
        ("Usable product", "REST API + chat UI on free-tier services")]
for i, (h, d) in enumerate(objs):
    col, row = i % 4, i // 4
    x, y = 0.6 + col * 3.07, 1.55 + row * 2.65
    card(s, x, y, 2.85, 2.4)
    badge(s, x + 0.25, y + 0.25, str(i + 1), d=0.55, size=16, fill=VIOLET if i % 2 else INDIGO)
    text(s, x + 0.25, y + 0.95, 2.4, 0.5, h, size=17, bold=True, color=INK)
    text(s, x + 0.25, y + 1.45, 2.4, 0.85, d, size=14, color=MUTED)

# 5. Brief review -------------------------------------------------------------
s = content_slide("Brief Review", "What the literature tells us",
                  "Bloom's 2-sigma motivates tutoring; LLMs help but hallucinate; RAG grounds them; agents add control.")
lit = [("Tutoring works", "One-to-one tutoring ≈ +2σ (Bloom, 1984); ITS raise scores but need hand-built domain models (Kulik & Fletcher, 2016)."),
       ("LLMs in education", "Great for explanation and practice, but risk factual errors and opaque sources (Kasneci et al., 2023; Ji et al., 2023)."),
       ("Retrieval-Augmented Generation", "Conditioning on retrieved passages improves factuality (Lewis et al., 2020); rewriting + reranking = advanced RAG (Gao et al., 2023)."),
       ("LLM agents & orchestration", "Reason-and-act loops (ReAct, 2023) and agent surveys (Wang et al., 2024); LangGraph makes workflows explicit state machines.")]
for i, (h, d) in enumerate(lit):
    col, row = i % 2, i // 2
    x, y = 0.6 + col * 6.15, 1.85 + row * 2.45
    card(s, x, y, 5.95, 2.2)
    text(s, x + 0.3, y + 0.2, 5.4, 0.5, h, size=19, bold=True, color=INDIGO, font=HEAD)
    text(s, x + 0.3, y + 0.75, 5.4, 1.35, d, size=15, color=TEXT)

# 6. Gaps -> solution -------------------------------------------------------------
s = content_slide("From Research Gaps to Design Choices", notes="Each gap maps to one concrete design choice.")
gaps = [("Not grounded in the syllabus", "Per-student RAG over uploaded notes"),
        ("No way to verify answers", "[S#] citations with file, page, relevance"),
        ("Same explanation for everyone", "Five learning modes in the prompt"),
        ("Single prompts are opaque", "LangGraph StateGraph + visible trace"),
        ("Keyword filters block topics", "Intent-based guardrail"),
        ("Follow-ups lose context", "Checkpointer memory + query rewriting")]
text(s, 0.6, 1.45, 5.6, 0.4, "GAP", size=13, bold=True, color=MUTED)
text(s, 7.15, 1.45, 5.6, 0.4, "STUDY BUDDY", size=13, bold=True, color=INDIGO)
for i, (g, d) in enumerate(gaps):
    y = 1.9 + i * 0.83
    card(s, 0.6, y, 5.6, 0.68, fill=RGBColor(0xF4, 0xF4, 0xF7))
    text(s, 0.85, y, 5.2, 0.68, g, size=16, color=TEXT, anchor=MSO_ANCHOR.MIDDLE)
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(6.38), Inches(y + 0.17), Inches(0.6), Inches(0.34))
    a.fill.solid()
    a.fill.fore_color.rgb = MINT
    a.line.fill.background()
    card(s, 7.15, y, 5.55, 0.68)
    text(s, 7.4, y, 5.2, 0.68, d, size=16, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)

# 7. Architecture ---------------------------------------------------------------------
s = content_slide("System Architecture", "React → FastAPI → LangGraph, backed by ChromaDB and MongoDB/SQLite",
                  "Follow a request from the browser through the API into the graph, and an upload into Chroma.")
s.shapes.add_picture(str(DOCS / "figures" / "architecture.png"), Inches(1.75), Inches(1.75), width=Inches(9.8))

# 8. LangGraph workflow ------------------------------------------------------------------
s = content_slide("LangGraph Workflow", "Every question is a run through this StateGraph",
                  "Point out the conditional edges: guardrail routes, and rerank decides grounded vs general.")
s.shapes.add_picture(str(DOCS / "figures" / "langgraph_workflow.png"), Inches(0.6), Inches(1.6), height=Inches(5.3))
nodes = [("preprocess", "Typo fixes, reset per-turn state"),
         ("guardrail", "Block harm & prompt injection; pick route"),
         ("retrieve", "Rewrite follow-up → vector search"),
         ("rerank", "0.75·vector + 0.25·keyword, de-dupe, threshold"),
         ("generate_rag", "Grounded answer with [S#] citations"),
         ("generate_general", "Labelled answer when notes don't cover it"),
         ("finalize", "Save turn in checkpointer memory")]
for i, (n, d) in enumerate(nodes):
    y = 1.65 + i * 0.75
    card(s, 7.3, y, 5.4, 0.62)
    text(s, 7.5, y, 1.95, 0.62, n, size=14, bold=True, color=INDIGO, anchor=MSO_ANCHOR.MIDDLE, font="Consolas")
    text(s, 9.45, y, 3.2, 0.62, d, size=13, color=TEXT, anchor=MSO_ANCHOR.MIDDLE)

# 9. LangChain implementation ------------------------------------------------------------------
s = content_slide("How LangChain Is Used", "Three pipelines built from LangChain components",
                  "Ingestion, retrieval and generation are each a composition of LangChain building blocks.")
pipes = [("Ingest", ["PyPDFLoader / Docx2txtLoader / TextLoader", "RecursiveCharacterTextSplitter (1000 / 150)",
                     "HuggingFaceEmbeddings (MiniLM)", "langchain_chroma.Chroma per student"]),
         ("Retrieve", ["Condense chain: history + follow-up → standalone query",
                       "similarity_search_with_relevance_scores (k = 6)", "Hybrid rerank + relevance threshold 0.35"]),
         ("Generate", ["ChatPromptTemplate + MessagesPlaceholder(history)", "ChatGroq gpt-oss-120b (answers), 20b (rewrite)",
                       "StrOutputParser · mode instructions · [S#] citations"])]
for i, (h, items) in enumerate(pipes):
    x = 0.6 + i * 4.1
    card(s, x, 1.85, 3.8, 4.85)
    badge(s, x + 0.3, 2.1, str(i + 1), fill=[INDIGO, MINT, VIOLET][i])
    text(s, x + 1.05, 2.12, 2.6, 0.6, h, size=22, bold=True, color=INK, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
    bullets(s, x + 0.3, 3.0, 3.3, 3.6, items, size=15, gap=10)
    if i < 2:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 3.83), Inches(4.05), Inches(0.24), Inches(0.4))
        a.fill.solid()
        a.fill.fore_color.rgb = MUTED
        a.line.fill.background()

# 10. Results -----------------------------------------------------------------------------------
s = content_slide("Results", "Tested end to end on an Operating Systems unit",
                  "Show the screenshot: answer from notes, source panel and LangGraph trace.")
s.shapes.add_picture(str(DOCS / "screenshots" / "03_citations_margin.jpg"), Inches(0.6), Inches(1.8), width=Inches(6.6))
res = [("“Coffman conditions for deadlock?”", "From notes · cited [S1] (0.67)"),
       ("Follow-up: “How do we avoid it?”", "Rewritten, answered with citation"),
       ("“Explain photosynthesis” (not in notes)", "Labelled general-knowledge answer"),
       ("“How to kill a process in Linux”", "Answered (old filter blocked it)"),
       ("Prompt-injection attempt", "Refused by guardrail"),
       ("Response time", "≈ 1 s small talk · 2–6 s answers")]
for i, (q, r) in enumerate(res):
    y = 1.8 + i * 0.8
    card(s, 7.5, y, 5.2, 0.68)
    text(s, 7.7, y + 0.02, 4.9, 0.35, q, size=13, bold=True, color=INK)
    text(s, 7.7, y + 0.33, 4.9, 0.33, r, size=13, color=RGBColor(0x0E, 0x7A, 0x55))

# 11. Tools -----------------------------------------------------------------------------------------
s = content_slide("Tools Used", notes="Group the tools by layer.")
tools = [("Agent orchestration", ["LangGraph 0.6", "SqliteSaver checkpointer"]),
         ("LLM framework", ["LangChain 0.3", "LCEL chains", "langchain-groq"]),
         ("Models", ["Groq gpt-oss-120b", "gpt-oss-20b", "all-MiniLM-L6-v2"]),
         ("Data", ["ChromaDB", "MongoDB", "SQLite"]),
         ("Parsing", ["pypdf", "docx2txt", "Text splitters"]),
         ("App & dev", ["FastAPI", "React + Vite", "Python 3.10", "pytest", "Git"])]
for i, (cat, items) in enumerate(tools):
    col, row = i % 3, i // 3
    x, y = 0.6 + col * 4.1, 1.55 + row * 2.7
    card(s, x, y, 3.8, 2.45)
    text(s, x + 0.3, y + 0.2, 3.3, 0.45, cat.upper(), size=13, bold=True, color=INDIGO)
    cx, cy = x + 0.3, y + 0.8
    for it in items:
        w = 0.25 + 0.105 * len(it)
        if cx + w > x + 3.6:
            cx, cy = x + 0.3, cy + 0.58
        chip = card(s, cx, cy, w, 0.45, fill=WHITE, line=SOFT, radius=0.5)
        text(s, cx, cy, w, 0.45, it, size=13, color=TEXT, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        cx += w + 0.12

# 12. Applications ------------------------------------------------------------------------------------
s = content_slide("Applications", notes="Mention that the same pipeline works on any document collection.")
apps = [("Personal study companion", "Revise your own notes with cited explanations, any time."),
        ("Exam preparation", "Exam mode key points and Quiz mode self-tests with answer keys."),
        ("Beginner concept building", "Easy and 3-Level modes go from analogy to depth."),
        ("Faculty support", "Routine doubts answered consistently with what was taught."),
        ("Inclusive & remote learning", "Free one-to-one style help for every student."),
        ("Corporate training & research", "Query manuals, SOPs or paper collections with citations.")]
for i, (h, d) in enumerate(apps):
    col, row = i % 2, i // 2
    x, y = 0.6 + col * 6.15, 1.55 + row * 1.75
    card(s, x, y, 5.95, 1.5)
    badge(s, x + 0.3, y + 0.42, str(i + 1), fill=MINT if i % 2 else INDIGO)
    text(s, x + 1.15, y + 0.22, 4.6, 0.45, h, size=18, bold=True, color=INK)
    text(s, x + 1.15, y + 0.7, 4.6, 0.7, d, size=15, color=MUTED)

# 13. SDGs ---------------------------------------------------------------------------------------------
s = content_slide("Sustainable Development Goals", "UN SDGs supported by the project",
                  "SDG 4 is primary; 9 and 10 are supporting.")
sdgs = [("4", "Quality Education", RGBColor(0xC5, 0x19, 0x2D), "Targets 4.3, 4.4",
         "Syllabus-aligned, personalised tutoring available to every student, with citations that build verification habits."),
        ("9", "Industry, Innovation & Infrastructure", RGBColor(0xFD, 0x69, 0x25), "Targets 9.5, 9.c",
         "Applies current agentic AI (LangChain, LangGraph, RAG) using open-weight models and open-source tools on ordinary laptops."),
        ("10", "Reduced Inequalities", RGBColor(0xDD, 0x13, 0x67), "Target 10.2",
         "Free, one-to-one style support for students who cannot afford private coaching.")]
for i, (n, name, col, tgt, d) in enumerate(sdgs):
    x = 0.6 + i * 4.1
    card(s, x, 1.85, 3.8, 4.1, fill=RGBColor(0xF7, 0xF7, 0xFA))
    top = card(s, x, 1.85, 3.8, 1.55, fill=col, radius=0.08)
    text(s, x + 0.3, 1.95, 1.3, 1.35, n, size=54, bold=True, color=WHITE, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 1.55, 1.95, 2.1, 1.35, name, size=16, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.3, 3.6, 3.3, 0.4, tgt, size=14, bold=True, color=col)
    text(s, x + 0.3, 4.05, 3.3, 2.5, d, size=15, color=TEXT, spacing=1.2)

# 14. Conclusion ----------------------------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
bg(s, INK)
title(s, "Conclusion & Future Scope", dark=True)
footer(s, len(prs.slides), dark=True)
text(s, 0.6, 1.6, 6.0, 0.4, "WHAT WE ACHIEVED", size=13, bold=True, color=SOFT)
bullets(s, 0.6, 2.05, 6.0, 4.5, [
    "A focused, verifiable and safe study assistant on top of a general LLM",
    "Four agents orchestrated as an explicit LangGraph StateGraph",
    "Every answer carries its sources and the graph path it took",
    "Runs on a laptop with free-tier, open-weight models",
], size=17, color=WHITE, gap=12)
text(s, 7.0, 1.6, 5.7, 0.4, "NEXT STEPS", size=13, bold=True, color=SOFT)
for i, f in enumerate(["OCR for scanned / handwritten notes", "Voice input and output", "Streaming responses",
                       "Spaced-repetition flashcards", "Instructor analytics dashboard", "Automated RAG faithfulness evaluation"]):
    y = 2.05 + i * 0.72
    card(s, 7.0, y, 5.7, 0.58, fill=RGBColor(0x2A, 0x29, 0x55), radius=0.2)
    text(s, 7.25, y, 5.3, 0.58, f, size=15, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.6, 6.25, 6.0, 0.6, "Thank you — questions?", size=26, bold=True, font=HEAD, color=WHITE)
s.notes_slide.notes_text_frame.text = "Summarise, list future work, invite questions."

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
