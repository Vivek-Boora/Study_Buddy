"""Diagrams for the BMSCE-format review deck, sized to the template's picture frames.

Each figure is drawn at the exact size of its frame on the slide, so a font size here is the size it
appears on the slide. Every figure is written twice: SVG (vector, embedded so PowerPoint stays sharp at
any zoom) and a 400-dpi PNG fallback for viewers that can't show SVG.

    python docs/figures/make_review_figures.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parent / "review"
OUT.mkdir(exist_ok=True)
BENCH = Path(__file__).resolve().parent / "benchmark.json"

INK, GREY, LINE = "#1F2937", "#4B5563", "#9CA3AF"
BLUE, GREEN, RED, AMBER, VIOLET = "#1F5FAD", "#1E8449", "#C0392B", "#A8650F", "#5B21B6"
FILL = {"grey": "#F3F4F6", "blue": "#EEF4FB", "green": "#EEF8F1", "red": "#FDF1F0", "amber": "#FDF6E9",
        "violet": "#F5F1FE", "white": "#FFFFFF"}
# Text becomes outlines in the SVG, so it looks the same on machines without this font.
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "svg.fonttype": "path"})

TITLE, SUB, LABEL = 12.5, 9.8, 9.5   # point sizes on the slide


def canvas(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, title, sub=None, edge=LINE, fill="white", tcolor=INK, tsize=TITLE, lw=1.1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.05",
                                fc=FILL.get(fill, fill), ec=edge, lw=lw))
    if sub:
        ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=tsize, color=tcolor,
                fontweight="bold")
        ax.text(x + w / 2, y + h * 0.3, sub, ha="center", va="center", fontsize=SUB, color=GREY,
                linespacing=1.15)
    elif title:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=tsize, color=tcolor,
                fontweight="bold")


def arrow(ax, a, b, color=GREY, ls="-", lw=1.2, rad=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, lw=lw, color=color, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}"))


def label(ax, x, y, text, color=GREY, ha="center", size=LABEL, **kw):
    ax.text(x, y, text, ha=ha, va="center", fontsize=size, color=color, **kw)


def save(fig, name):
    fig.savefig(OUT / f"{name}.svg", facecolor="white")
    fig.savefig(OUT / f"{name}.png", dpi=400, facecolor="white")
    plt.close(fig)


# 1. Problem (10 x 2.5) -------------------------------------------------------------
fig, ax = canvas(10, 2.5)
label(ax, 0.2, 2.32, "TODAY", color=GREY, ha="left", fontweight="bold")
box(ax, 0.2, 1.42, 1.45, 0.62, "Student", fill="grey")
for i, (t, s) in enumerate([("Faculty / peers", "not available"), ("Web search", "not on the syllabus"),
                            ("General chatbot", "no source given")]):
    x = 2.15 + i * 2.2
    box(ax, x, 1.42, 1.9, 0.62, t)
    label(ax, x + 0.95, 1.2, s, color=RED, fontweight="bold")
    if i:
        label(ax, x - 0.15, 1.73, "or", color=GREY, style="italic")
arrow(ax, (1.65, 1.73), (2.15, 1.73), color=LINE)
box(ax, 8.95, 1.42, 0.85, 0.62, "Exam", fill="grey")
arrow(ax, (8.75, 1.73), (8.95, 1.73), color=LINE)
ax.plot([0.2, 9.8], [0.95, 0.95], color=LINE, lw=0.8, ls=(0, (4, 3)))
label(ax, 0.2, 0.78, "STUDY BUDDY", color=BLUE, ha="left", fontweight="bold")
box(ax, 0.2, 0.05, 1.45, 0.55, "Student", fill="grey")
box(ax, 2.15, 0.02, 6.6, 0.62, "", edge=BLUE, fill="blue", lw=1.5)
for i, (t, c) in enumerate([("from your notes", GREEN), ("cited [S1] · page", BLUE), ("in your learning mode", AMBER)]):
    label(ax, 3.25 + i * 2.2, 0.33, t, color=c, size=11.5, fontweight="bold")
box(ax, 8.95, 0.05, 0.85, 0.55, "Exam", fill="grey")
arrow(ax, (1.65, 0.33), (2.15, 0.33), color=BLUE)
arrow(ax, (8.75, 0.33), (8.95, 0.33), color=BLUE)
save(fig, "problem")

# 2. Objectives (10 x 2.5) ----------------------------------------------------------
fig, ax = canvas(10, 2.5)
objs = [("O1", "Grounded answers", "RAG over the student's notes"),
        ("O2", "Agent orchestration", "4 agents as LangGraph nodes"),
        ("O3", "Verifiable output", "[S#] citations, file + page"),
        ("O4", "Personalisation", "five learning modes"),
        ("O5", "Conversation memory", "memory + follow-up rewriting"),
        ("O6", "Student safety", "block harm, not topics"),
        ("O7", "Privacy", "isolated data per student"),
        ("O8", "Usable product", "API + React dashboard")]
for i, (code, t, s) in enumerate(objs):
    col, row = i % 4, i // 4
    x, y = 0.1 + col * 2.47, 1.3 - row * 1.25
    box(ax, x, y, 2.32, 1.12, "", edge=GREEN, fill="green")
    label(ax, x + 0.15, y + 0.88, code, color=GREEN, ha="left", fontweight="bold")
    label(ax, x + 0.15, y + 0.56, t, color=INK, ha="left", size=TITLE, fontweight="bold")
    label(ax, x + 0.15, y + 0.24, s, color=GREY, ha="left", size=SUB)
save(fig, "objectives")

# 3. Gap map (10 x 2.91) ------------------------------------------------------------
fig, ax = canvas(10, 2.91)
label(ax, 0.15, 2.76, "RESEARCH GAP", color=RED, ha="left", fontweight="bold")
label(ax, 6.05, 2.76, "STUDY BUDDY", color=GREEN, ha="left", fontweight="bold")
pairs = [("G1", "chatbots aren't grounded in the syllabus", "O1", "per-student RAG + syllabus Library"),
         ("G2", "no way to verify where answers come from", "O3", "[S#] citations with file and page"),
         ("G3", "the same explanation for every learner", "O4", "five learning modes"),
         ("G4", "single prompts are opaque, hard to control", "O2", "LangGraph StateGraph + live trace"),
         ("G5", "keyword filters block study topics", "O6", "intent-based guardrail")]
for i, (g, gt, o, ot) in enumerate(pairs):
    y = 2.17 - i * 0.52
    box(ax, 0.15, y, 5.2, 0.42, "", edge=RED, fill="red")
    label(ax, 0.32, y + 0.21, g, color=RED, ha="left", size=11, fontweight="bold")
    label(ax, 0.85, y + 0.21, gt, color=INK, ha="left", size=11)
    arrow(ax, (5.45, y + 0.21), (5.95, y + 0.21))
    box(ax, 6.05, y, 3.8, 0.42, "", edge=GREEN, fill="green")
    label(ax, 6.22, y + 0.21, o, color=GREEN, ha="left", size=11, fontweight="bold")
    label(ax, 6.72, y + 0.21, ot, color=INK, ha="left", size=11)
save(fig, "gap_map")

# 4. Architecture (9.92 x 3.07) -------------------------------------------------------
fig, ax = canvas(9.92, 3.07)
box(ax, 0.1, 2.3, 1.55, 0.68, "Student", "React dashboard", fill="grey")
box(ax, 2.45, 2.3, 7.37, 0.68, "FastAPI backend", "streams every LangGraph step to the dashboard",
    edge=BLUE, fill="blue", tcolor=BLUE, lw=1.5)
arrow(ax, (1.65, 2.74), (2.45, 2.74), color=BLUE)
arrow(ax, (2.45, 2.52), (1.65, 2.52), color=GREY)
label(ax, 2.05, 2.88, "question", color=BLUE, size=9)
label(ax, 2.05, 2.38, "answer", color=GREY, size=9)
mids = [("Upload", "loaders → splitter\n→ embeddings", "white", INK, LINE),
        ("LangGraph", "8 nodes · memory", "violet", VIOLET, "#7C3AED"),
        ("LangChain + Groq", "LCEL · gpt-oss", "green", GREEN, GREEN),
        ("Guardrail", "LLM classifier", "amber", AMBER, AMBER)]
for i, (t, s, f, tc, ec) in enumerate(mids):
    x = 0.1 + i * 2.45
    box(ax, x, 1.18, 2.27, 0.88, t, s, edge=ec, fill=f, tcolor=tc)
    arrow(ax, (x + 1.13, 2.3), (x + 1.13, 2.06), color=LINE, ls=(0, (3, 2)))
box(ax, 0.1, 0.05, 4.62, 0.82, "ChromaDB", "student notes + shared syllabus Library", edge=GREEN, fill="green",
    tcolor=GREEN)
box(ax, 5.0, 0.05, 4.82, 0.82, "Chat history", "MongoDB, or SQLite as fallback", fill="grey")
arrow(ax, (1.23, 1.18), (1.23, 0.87))
arrow(ax, (3.68, 1.18), (3.68, 0.87))
arrow(ax, (6.13, 1.18), (6.13, 0.87))
label(ax, 1.5, 1.02, "store", size=9, ha="left")
label(ax, 3.95, 1.02, "retrieve", size=9, ha="left")
save(fig, "architecture")

# 5. LangGraph workflow (10 x 3.55) -----------------------------------------------------
rows = json.loads(BENCH.read_text())


def median(node):
    vals = sorted(r["nodes"][node] for r in rows if node in r["nodes"])
    if not vals:
        return None
    mid = len(vals) // 2
    return vals[mid] if len(vals) % 2 else round((vals[mid - 1] + vals[mid]) / 2)


def ms(node):
    v = median(node)
    return "" if v is None else (f"{v} ms" if v < 1000 else f"{v / 1000:.1f} s")


fig, ax = canvas(10, 3.55)
W, H = 1.42, 0.72
box(ax, 0.05, 1.5, W, H, "preprocess", ms("preprocess"))
box(ax, 1.75, 1.5, W, H, "guardrail", ms("guardrail"), edge=AMBER, fill="amber", tcolor=AMBER)
box(ax, 3.65, 2.65, W, H, "smalltalk", ms("smalltalk"))
box(ax, 3.65, 1.5, W, H, "retrieve", ms("retrieve"), edge=GREEN, fill="green", tcolor=GREEN)
box(ax, 5.4, 1.5, W, H, "rerank", ms("rerank"), edge=GREEN, fill="green", tcolor=GREEN)
box(ax, 7.2, 2.1, 1.65, H, "answer: notes", ms("generate_rag"), edge=BLUE, fill="blue", tcolor=BLUE)
box(ax, 7.2, 0.88, 1.65, H, "answer: general", ms("generate_general"), edge=BLUE, fill="blue", tcolor=BLUE)
box(ax, 9.05, 1.5, 0.9, H, "finalize", ms("finalize"), fill="grey", tsize=11)
arrow(ax, (1.47, 1.86), (1.75, 1.86))
arrow(ax, (3.17, 2.05), (3.65, 2.95), ls=(0, (3, 2)))
arrow(ax, (3.17, 1.86), (3.65, 1.86), ls=(0, (3, 2)))
arrow(ax, (3.17, 1.6), (7.2, 1.08), ls=(0, (3, 2)))
arrow(ax, (5.07, 1.86), (5.4, 1.86))
arrow(ax, (6.82, 2.0), (7.2, 2.38), ls=(0, (3, 2)), color=GREEN)
arrow(ax, (6.82, 1.7), (7.2, 1.3), ls=(0, (3, 2)), color=RED)
arrow(ax, (8.85, 2.4), (9.2, 2.22))
arrow(ax, (8.85, 1.25), (9.2, 1.5))
ax.plot([5.07, 9.5], [3.01, 3.01], color=LINE, lw=1.2)
arrow(ax, (9.5, 3.01), (9.5, 2.22), color=LINE)
ax.plot([2.46, 2.46, 9.5], [1.5, 0.55, 0.55], color=RED, lw=1.2, ls=(0, (3, 2)))
arrow(ax, (9.5, 0.55), (9.5, 1.5), color=RED, ls=(0, (3, 2)))
label(ax, 3.05, 2.65, "small talk", size=9)
label(ax, 3.42, 2.0, "notes", size=9)
label(ax, 4.9, 1.2, "no notes", size=9)
label(ax, 6.78, 2.42, "relevant", color=GREEN, size=9, ha="right")
label(ax, 6.9, 1.82, "score < 0.35", color=RED, size=9, ha="left")
label(ax, 5.8, 0.38, "off-topic or harmful → declined, straight to finalize", color=RED, size=9.5)
label(ax, 0.05, 3.38, "Median time per step (measured)", color=BLUE, ha="left", size=10,
      fontweight="bold")
label(ax, 0.05, 0.1, "dashed = conditional edge", color=GREY, ha="left", size=9)
save(fig, "workflow")

# 6. Results — measured latency per route (10 x 3.09) -------------------------------------
groups = {"Answer from notes": "documents", "General knowledge": "general", "Small talk": "smalltalk",
          "Declined / refused": "blocked"}
fig = plt.figure(figsize=(10, 3.09))
ax = fig.add_axes([0.22, 0.17, 0.55, 0.66])
fig.text(0.01, 0.92, f"Time per question, split by LangGraph step  (mean of {len(rows)} real questions)",
         fontsize=11.5, color=INK, fontweight="bold")
segments = [("guardrail (LLM)", AMBER), ("retrieve + rerank", GREEN), ("LLM answer", BLUE), ("other steps", LINE)]
labels, data, totals = [], [], []
for name, route in groups.items():
    rs = [r for r in rows if r["route"] == route]
    if not rs:
        continue

    def avg(f, rs=rs):
        return sum(f(r) for r in rs) / len(rs)

    guard = avg(lambda r: r["nodes"].get("guardrail", 0))
    retrieve = avg(lambda r: r["nodes"].get("retrieve", 0) + r["nodes"].get("rerank", 0))
    generate = avg(lambda r: sum(r["nodes"].get(k, 0) for k in ("generate_rag", "generate_general", "smalltalk")))
    other = avg(lambda r: sum(r["nodes"].get(k, 0) for k in ("preprocess", "finalize")))
    labels.append(f"{name} (n={len(rs)})")
    data.append((guard, retrieve, generate, other))
    totals.append(avg(lambda r: r["total_ms"]))      # end-to-end time, as reported in the tables
ys = list(range(len(labels)))[::-1]
for y, parts, total in zip(ys, data, totals):
    left = 0
    for val, (_, color) in zip(parts, segments):
        ax.barh(y, val, left=left, color=color, height=0.6)
        left += val
    ax.text(left + 45, y, f"{total / 1000:.2f} s" if total >= 100 else f"{total:.0f} ms", va="center",
            fontsize=11, color=INK, fontweight="bold")
ax.set_yticks(ys)
ax.set_yticklabels(labels, fontsize=10.5, color=INK)
ax.set_xlabel("milliseconds", fontsize=9.5, color=GREY)
ax.tick_params(axis="x", labelsize=9.5, colors=GREY)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(LINE)
ax.set_xlim(0, max(sum(d) for d in data) * 1.2)
for i, (name, color) in enumerate(segments):
    fig.patches.append(FancyBboxPatch((0.8, 0.74 - i * 0.12), 0.014, 0.06, transform=fig.transFigure,
                                      fc=color, ec="none", boxstyle="square,pad=0"))
    fig.text(0.82, 0.75 - i * 0.12, name, fontsize=10.5, color=INK)
fig.text(0.8, 0.14, "Off-topic and harmful\nrequests stop at the\nguardrail in under 1 s.", fontsize=9.8, color=GREY)
fig.savefig(OUT / "results.svg", facecolor="white")
fig.savefig(OUT / "results.png", dpi=400, facecolor="white")
plt.close(fig)
print("figures written to", OUT)
