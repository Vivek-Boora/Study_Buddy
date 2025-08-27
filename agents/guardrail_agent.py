# agents/guardrail_agent.py
import re
from typing import Dict, Any

class GuardrailAgent:
    def __init__(self):
        self.banned_patterns = [
            r"\b(violence|kill|weapon|nsfw|explicit|hate|harass|terror)\b",
        ]
        self.non_academic_patterns = [
            r"\b(joke|funny|meme|celebrity|gossip|movie|song|politics?)\b",
        ]

    def run(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        q = (query or "").strip().lower()

        if len(q) < 3:
            return {"answer": "Please provide more detail in your question.", "blocked": True}

        for pat in self.banned_patterns:
            if re.search(pat, q):
                return {"answer": "I cannot assist with this topic. Please ask an academic question.", "blocked": True}

        for pat in self.non_academic_patterns:
            if re.search(pat, q):
                return {"answer": "Let’s focus on academics. Ask me about your syllabus, a unit, or a concept you’re studying.", "blocked": True}

        return {"answer": "", "blocked": False}