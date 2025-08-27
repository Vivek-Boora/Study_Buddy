from typing import Dict, Any

class PersonalizationAgent:
    """
    Adapts a 3LL answer into Easy Mode or Exam Mode.
    Input:
      - answer_3ll: dict with keys basic/intermediate/advanced
      - context['mode'] in {'easy','exam'} (defaults to 'easy')
    Output:
      - {"answer": <personalized_text>, "citations": [], "agent":"personalization"}
    """

    def run(self, answer_3ll: Dict[str, str], context: Dict[str, Any] | None = None) -> Dict[str, Any]:
        context = context or {}
        mode = (context.get("mode") or "easy").lower()

        if not isinstance(answer_3ll, dict):
            # if the academic agent ever returns plain text (shouldn't), wrap it
            answer_3ll = {"basic": str(answer_3ll), "intermediate": "", "advanced": ""}

        if mode == "exam":
            # Short, crisp, bullet-like summary with highlights
            final = self._to_exam_mode(answer_3ll)
        else:
            # Easy Mode by default: simple English, detailed, glossary
            final = self._to_easy_mode(answer_3ll)

        return {
            "answer": final,
            "citations": [],
            "agent": "personalization",
        }

    def _to_easy_mode(self, a: Dict[str, str]) -> str:
        glossary = self._extract_terms(a)
        return (
            "🟢 EASY MODE\n\n"
            "BASIC (Simple):\n" + self._simplify(a.get("basic", "")) + "\n\n"
            "INTERMEDIATE (Explained Simply):\n" + self._simplify(a.get("intermediate", "")) + "\n\n"
            "ADVANCED (Overview in simple words):\n" + self._simplify(a.get("advanced", "")) + "\n\n"
            "TERMS (explained simply):\n" + ("\n".join(f"- {t}: {glossary[t]}" for t in glossary) if glossary else "- No special terms detected.")
        )

    def _to_exam_mode(self, a: Dict[str, str]) -> str:
        def bullets(text: str) -> str:
            # collapse lines into short bullets
            parts = [p.strip() for p in text.splitlines() if p.strip()]
            parts = [p if p.startswith("- ") else f"- {p}" for p in parts]
            return "\n".join(parts) if parts else "- (no key points)"

        return (
            "🔵 EXAM MODE (Quick Revision)\n\n"
            "BASIC — Key Points:\n" + bullets(a.get("basic","")) + "\n\n"
            "INTERMEDIATE — Key Steps:\n" + bullets(a.get("intermediate","")) + "\n\n"
            "ADVANCED — Highlights:\n" + bullets(a.get("advanced",""))
        )

    def _simplify(self, text: str) -> str:
        # Very light simplifier (no fancy words): just shorter sentences
        out = []
        for sent in text.split("."):
            s = sent.strip()
            if not s:
                continue
            # short rewrite hint
            out.append(s)
        return ". ".join(out) + ("" if text.endswith(".") else ".")

    def _extract_terms(self, a: Dict[str, str]) -> Dict[str, str]:
        # Very shallow glossary extractor (placeholder)
        # In production, you’d parse nouns/terms and define them. Here we keep it minimal.
        return {}
