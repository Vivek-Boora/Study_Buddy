"""Builds docs/Study_Buddy_AAT_Review.pptx from the department's final-presentation template.

docs/template/bmsce_final_template.pptx is the department deck already cut down to the 11 slides used here
(theme fonts set to Times New Roman). This script only fills text, swaps pictures and removes shapes that
have no counterpart, so layout, colours and footers stay exactly as in the template.

    python docs/make_review_ppt.py
"""
from pathlib import Path

from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.util import Inches

DOCS = Path(__file__).resolve().parent
TEMPLATE = DOCS / "template" / "bmsce_final_template.pptx"
FIGS = DOCS / "figures" / "review"
OUT = DOCS / "Study_Buddy_AAT_Review.pptx"
DATE = "31 October 2026"
FONT = "Times New Roman"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
SVG_EXT = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
ASVG = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"

prs = Presentation(str(TEMPLATE))
S = list(prs.slides)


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


def remove_element(slide, el):
    """Remove a shape and drop the parts it pointed to (pictures, charts), so nothing is carried along unseen."""
    rids = {v for node in el.iter() for k, v in node.attrib.items() if k in (f"{R}id", f"{R}embed")}
    el.getparent().remove(el)
    for rid in rids:
        slide.part.drop_rel(rid)


def delete(slide, *names):
    for n in names:
        remove_element(slide, shp(slide, n)._element)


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


def clear_body(slide):
    """Remove everything except the title, logo and footer placeholders."""
    keep = {"Title 1", "Graphic 4"}
    for sh in list(slide.shapes):
        if sh.name in keep or sh.is_placeholder:
            continue
        remove_element(slide, sh._element)


# The footer date is the template's automatic date field (it shows the day the deck is opened); kept as is.

# 1 Title -----------------------------------------------------------------------------------
s = S[0]
runs = s.shapes.title.text_frame.paragraphs[0].runs
runs[3].text = "Agentic AI (26CD7PEAAI) – Alternative Assessment Tool (AAT) Presentation on"
runs[4].text = "Study Buddy: An Agentic RAG Study Assistant using LangChain and LangGraph"
set_paras(shp(s, "Team name 1"), ["Vivek Boora"])
set_paras(shp(s, "Team USN 1"), ["1BM23AD073"])
set_paras(shp(s, "Team name 2"), ["Nitin"])
set_paras(shp(s, "Team USN 2"), ["1BM24AD404"])
delete(s, "Team name 3", "Team USN 3")
set_paras(shp(s, "Guide"), ["Dr. Seemanthini K", "Associate Professor & Head", "Dept of AI & DS"])
notes(s, "Introduce Study Buddy and the team.")

# 2 Table of contents ----------------------------------------------------------------------------
s = S[1]
items = ["Abstract", "Problem Statement and Objectives", "System Architecture", "LangGraph Workflow",
         "Implementation", "Tools Used", "Results", "Applications and SDGs", "Conclusion"]
ovals = ["Oval 9", "Oval 12", "Oval 15", "Oval 18", "Oval 21", "Oval 24", "Oval 27", "Oval 30", "Oval 33"]
for i, label in enumerate(items):
    set_paras(shp(s, ovals[i]), [str(i + 1)])          # agenda order 1-9 (not slide numbers)
    set_paras(shp(s, f"TOC item {i + 1}"), [label])
delete(s, "TOC tile 10", "Oval 36", "TOC item 10", "TextBox 38")   # TextBox 38: "Circle shows the slide number"
notes(s, "Roadmap of the talk, in order.")

# 3 Abstract ----------------------------------------------------------------------------------------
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
set_paras(shp(s, "TextBox 20"), ["≈ 2 s"])
set_paras(shp(s, "TextBox 21"), ["answer from notes, with page citations"])
set_paras(shp(s, "TextBox 22"), ["< 1 s"])
set_paras(shp(s, "TextBox 23"), ["to decline an off-topic or harmful request"])
set_paras(shp(s, "TextBox 24"), ["Every answer shows its sources and the path it took through the graph."])
notes(s, "Students upload notes and ask questions; a LangGraph workflow of four agents answers from those notes "
         "with citations, in about two seconds.")

# 4 Problem statement and objectives ----------------------------------------------------------------
s = S[3]
s.shapes.title.text_frame.paragraphs[0].runs[0].text = "Problem Statement and Objectives"
for r in s.shapes.title.text_frame.paragraphs[0].runs[1:]:
    r._r.getparent().remove(r._r)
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
set_paras(shp(s, "TextBox 21"), ["Build a study assistant that answers from a student's own material, cites its sources "
                                 "and adapts to the learner."])
notes(s, "Each problem on the left maps to the objective on the right that solves it.")

# 5 System architecture ---------------------------------------------------------------------------------
s = S[4]
s.shapes.title.text_frame.paragraphs[0].runs[0].text = "System Architecture"
clear_body(s)
picture(s, "architecture", 0.75, 1.75, 11.9)
notes(s, "React dashboard to FastAPI to the LangGraph workflow; ChromaDB holds each student's notes and the syllabus.")

# 6 LangGraph workflow -------------------------------------------------------------------------------------
s = S[5]
s.shapes.title.text_frame.paragraphs[0].runs[0].text = "LangGraph Workflow"
clear_body(s)
picture(s, "workflow", 0.95, 1.5, 11.5)
notes(s, "Every question is one run through this StateGraph; dashed edges are conditional. Times are measured medians.")

# 7 Implementation ---------------------------------------------------------------------------------------------
s = S[6]
s.shapes.title.text_frame.paragraphs[0].runs[0].text = "Implementation: LangChain and LangGraph"
set_paras(shp(s, "Rounded Rectangle 7"), ["LangChain (building blocks)"])
set_paras(shp(s, "Rounded Rectangle 8"), ["Load notes with PDF, DOCX and text loaders"])
set_paras(shp(s, "Rounded Rectangle 10"), ["Split into 1,000-character chunks"])
set_paras(shp(s, "Rounded Rectangle 12"), ["Embed with MiniLM, store in ChromaDB"])
set_paras(shp(s, "Rounded Rectangle 14"), ["LCEL chain: prompt → Groq model → parser"])
set_paras(shp(s, "Rounded Rectangle 15"), ["gpt-oss-120b"])
set_paras(shp(s, "Rounded Rectangle 16"), ["top-k 6"])
set_paras(shp(s, "Rounded Rectangle 17"), ["threshold 0.35"])
set_paras(shp(s, "Rounded Rectangle 18"), ["LangGraph (workflow)"])
set_paras(shp(s, "Rounded Rectangle 19"), ["preprocess, then LLM guardrail"])
set_paras(shp(s, "Rounded Rectangle 21"), ["Route: small talk, notes or general"])
set_paras(shp(s, "Rounded Rectangle 23"), ["retrieve → rerank → answer"])
set_paras(shp(s, "Rounded Rectangle 25"), ["finalize: save the turn to memory"])
set_paras(shp(s, "Rounded Rectangle 26"), ["8 nodes"])
set_paras(shp(s, "Rounded Rectangle 27"), ["4 agents"])
set_paras(shp(s, "Rounded Rectangle 28"), ["per-chat memory"])
set_paras(shp(s, "TextBox 29"), ["Each LangGraph step is streamed to the dashboard as it runs"])
notes(s, "LangChain supplies the building blocks; LangGraph wires them into a controllable workflow.")

# 8 Tools used ------------------------------------------------------------------------------------------------------
s = S[7]
s.shapes.title.text_frame.paragraphs[0].runs[0].text = "Tools Used"
set_paras(shp(s, "TextBox 8"), ["4"])
set_paras(shp(s, "TextBox 9"), ["cooperating agents"])
set_paras(shp(s, "TextBox 11"), ["8"])
set_paras(shp(s, "TextBox 12"), ["LangGraph nodes"])
set_paras(shp(s, "TextBox 14"), ["5"])
set_paras(shp(s, "TextBox 15"), ["learning modes"])
set_paras(shp(s, "TextBox 16"), ["Software stack"])
for name, label in zip(["Rounded Rectangle 17", "Rounded Rectangle 18", "Rounded Rectangle 19", "Rounded Rectangle 20",
                        "Rounded Rectangle 21", "Rounded Rectangle 22", "Rounded Rectangle 23"],
                       ["LangGraph", "LangChain", "Groq", "ChromaDB", "FastAPI", "React", "MiniLM"]):
    set_paras(shp(s, name), [label])
set_paras(shp(s, "TextBox 25"), ["Python 3.10 backend, React dashboard, free-tier Groq models, open-source everything else"])
notes(s, "The AI stack is LangChain and LangGraph; the rest runs on a laptop.")

# 9 Results ---------------------------------------------------------------------------------------------------------
s = S[8]
s.shapes.title.text_frame.paragraphs[0].runs[0].text = "Results"
delete(s, "Fronts figure", "Hypervolume chart")
picture(s, "results", 1.0, 1.4, 11.3)
set_paras(shp(s, "TextBox 10"), ["2.15 s"])
set_paras(shp(s, "TextBox 11"), ["average answer from notes, retrieval + LLM"])
set_paras(shp(s, "TextBox 13"), ["0.79 s"])
set_paras(shp(s, "TextBox 14"), ["LLM guardrail declines off-topic or harmful requests"])
set_paras(shp(s, "TextBox 16"), ["10 / 10"])
set_paras(shp(s, "TextBox 17"), ["offline tests pass: guardrail, reranker, routing"])
notes(s, "Measured on eleven real questions streamed through the API (docs/figures/run_benchmark.py).")

# 10 Applications and SDGs -------------------------------------------------------------------------------------------
s = S[9]
s.shapes.title.text_frame.paragraphs[0].runs[0].text = "Applications and SDGs"
for oval, letter, head_box, head, body_box, body in [
        ("Oval 8", "S", "TextBox 9", "Students", "TextBox 10", "Revise notes and syllabus with cited answers"),
        ("Oval 12", "E", "TextBox 13", "Exam prep", "TextBox 14", "Exam mode and quizzes with answer keys"),
        ("Oval 16", "F", "TextBox 17", "Faculty", "TextBox 18", "Routine doubts answered as taught"),
        ("Oval 20", "B", "TextBox 21", "Beyond college", "TextBox 22", "Manuals, SOPs and research papers")]:
    set_paras(shp(s, oval), [letter])
    set_paras(shp(s, head_box), [head])
    set_paras(shp(s, body_box), [body])
set_paras(shp(s, "Rounded Rectangle 24"), ["SDG 4  Quality Education"])
set_paras(shp(s, "Rounded Rectangle 25"), ["SDG 9  Industry, Innovation, Infrastructure"])
set_paras(shp(s, "Rounded Rectangle 26"), ["SDG 10  Reduced Inequalities"])
set_paras(shp(s, "TextBox 27"), ["SDG 4 is primary: free, syllabus-aligned, one-to-one style help for every student"])
notes(s, "Who uses it, and the UN goals it supports.")

# 11 Conclusion ------------------------------------------------------------------------------------------------------
s = S[10]
for head_box, head, body_box, body in [
        ("TextBox 9", "Grounded answers", "TextBox 10", "From the student's notes and syllabus, with page citations"),
        ("TextBox 13", "Agentic workflow", "TextBox 14", "Four agents in one LangGraph StateGraph, every step visible"),
        ("TextBox 17", "Safe and on task", "TextBox 18", "An LLM guardrail declines off-topic and harmful requests")]:
    set_paras(shp(s, head_box), [head])
    set_paras(shp(s, body_box), [body])
for name, label in zip(["Rounded Rectangle 20", "Rounded Rectangle 21", "Rounded Rectangle 22", "Rounded Rectangle 23"],
                       ["OCR for scanned notes", "Voice input", "Flashcards from notes", "Instructor dashboard"]):
    set_paras(shp(s, name), [label])
notes(s, "Three takeaways and next steps; thank the panel and invite questions.")

# Times New Roman on every run (the theme fonts already are; this covers runs with their own font set)
for slide in S:
    for sh in slide.shapes:
        if sh.has_text_frame:
            for para in sh.text_frame.paragraphs:
                for r in para.runs:
                    r.font.name = FONT

prs.core_properties.title = "Study Buddy: An Agentic RAG Study Assistant using LangChain and LangGraph"
prs.core_properties.author = "Vivek Boora, Nitin"
prs.core_properties.last_modified_by = "Vivek Boora, Nitin"
prs.save(OUT)


def refresh_slide_title_index(path, titles):
    """docProps/app.xml keeps an index of slide titles; the template's (old project's) titles are replaced."""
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
        import os
        os.close(fd)
        tmp = Path(tmp_name)
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for n, data in items.items():
                zout.writestr(n, data)
        shutil.move(str(tmp), path)


refresh_slide_title_index(OUT, ["Study Buddy"] + [s.shapes.title.text_frame.text.strip() for s in S[1:]])
print("saved", OUT, len(prs.slides), "slides")
