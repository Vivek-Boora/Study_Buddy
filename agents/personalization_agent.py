"""
PersonalizationAgent — query clean-up (typo tolerance) and learning-mode styling.

Fixes over the previous version:
  * no longer lower-cases the whole query or rewrites substrings ("network" -> "networkk")
  * a generic dictionary spellchecker is no longer used: it "corrected" names and technical
    terms (Coffman -> Hoffman). Known study typos are fixed here, and the retrieval query is
    additionally rewritten by the LLM (AcademicAgent.condense), which handles the rest
  * learning modes are applied inside the LLM prompt instead of by post-editing the answer
"""
import re
from typing import Any, Dict, List

MODES: Dict[str, Dict[str, str]] = {
    "standard": {
        "label": "Standard",
        "instruction": "Give a clear, well-structured explanation with headings or bullet points where useful, "
                       "and one short example.",
    },
    "easy": {
        "label": "Easy (beginner)",
        "instruction": "Explain like a patient tutor to a beginner: simple words, an everyday analogy, a small "
                       "worked example, and a 2-3 line recap at the end. Avoid jargon or define it immediately.",
    },
    "exam": {
        "label": "Exam prep",
        "instruction": "Write an exam-ready answer: a crisp definition first, then numbered key points, any "
                       "formula or diagram description, an advantages/limitations list if relevant, and end with "
                       "'Likely exam questions' (3 short questions). Be concise.",
    },
    "three_level": {
        "label": "3-Level (basic → advanced)",
        "instruction": "Answer in exactly three sections with these headings: '### 🔹 Basic', '### 🔸 Intermediate', "
                       "'### 🔺 Advanced'. Basic uses an analogy, Intermediate gives step-by-step mechanics, "
                       "Advanced covers technical depth, edge cases and real-world/research applications.",
    },
    "quiz": {
        "label": "Quiz me",
        "instruction": "Create a 5-question multiple-choice quiz on the topic. For each question give options "
                       "A-D. After all questions, add an '### Answer key' section with the correct option and a "
                       "one-line explanation for each.",
    },
}

# Frequent study-vocabulary typos the generic dictionary doesn't fix well.
COMMON_TYPOS = {
    "algoritm": "algorithm", "algorithim": "algorithm", "alogrithm": "algorithm",
    "artifical": "artificial", "inteligence": "intelligence", "intellegence": "intelligence",
    "databse": "database", "netwrok": "network", "programing": "programming",
    "recurssion": "recursion", "eqaution": "equation", "theorm": "theorem",
    "photosynthsis": "photosynthesis", "thermodynamcis": "thermodynamics",
    "machne": "machine", "lerning": "learning", "explian": "explain", "defination": "definition",
}

WORD = re.compile(r"[A-Za-z]+")


class PersonalizationAgent:
    def preprocess_query(self, query: str) -> Dict[str, Any]:
        original = (query or "").strip()
        cleaned = re.sub(r"\s+", " ", original)
        corrections: List[str] = []

        def fix(match: re.Match) -> str:
            word = match.group(0)
            lower = word.lower()
            new = COMMON_TYPOS.get(word.lower())
            if not new:
                return word
            corrections.append(f"{word} → {new}")
            return new

        processed = WORD.sub(fix, cleaned)
        return {"original_query": original, "processed_query": processed, "corrections": corrections}

    @staticmethod
    def mode_instruction(mode: str) -> str:
        return MODES.get(mode, MODES["standard"])["instruction"]

    @staticmethod
    def available_modes() -> Dict[str, str]:
        return {k: v["label"] for k, v in MODES.items()}
