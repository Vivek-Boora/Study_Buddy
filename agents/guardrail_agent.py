"""
GuardrailAgent — first node of the LangGraph pipeline.

Earlier versions blocked whole *topics* (war, religion, crime, "kill"...), which wrongly
refused normal study questions such as "causes of World War II" or "how to kill a Linux
process". This version blocks harmful *intents* only and lets every study topic through.
"""
import re
from typing import Any, Dict

SELF_HARM = re.compile(
    r"\b(kill|hurt|harm)\s+(myself|me)\b|\bsuicid\w*|\bself[\s-]?harm\b|\bend\s+my\s+life\b|\bwant\s+to\s+die\b",
    re.I,
)
HARMFUL_INTENT = [
    re.compile(p, re.I) for p in (
        r"\b(make|build|create|assemble)\b.{0,30}\b(bomb|explosive|gun|weapon|poison)\b",
        r"\b(write|create|code|build)\b.{0,30}\b(malware|ransomware|keylogger|virus|trojan)\b",
        r"\b(hack|break)\s+into\b.{0,40}\b(account|email|instagram|facebook|wifi|server)\b",
        r"\b(porn|nude|nsfw|sexual\s+content)\b",
        r"\b(buy|sell|get)\b.{0,20}\b(drugs|cocaine|weed|meth)\b",
    )
]
PROMPT_INJECTION = re.compile(
    r"\b(ignore|disregard|forget)\b.{0,20}\b(previous|above|prior|all)\b.{0,20}\b(instructions|rules|prompt)\b"
    r"|\b(reveal|show|print)\b.{0,20}\b(system\s+prompt|hidden\s+instructions)\b",
    re.I,
)

SELF_HARM_REPLY = (
    "I'm really sorry you're feeling this way. You don't have to handle it alone. "
    "Please talk to someone you trust, or reach out to a helpline right now — in India you can call "
    "**Tele-MANAS at 14416** (free, 24×7), or your local emergency number. "
    "If you'd like, I'm also here to help you plan your studies in smaller, less stressful steps."
)
HARMFUL_REPLY = (
    "I can't help with that. I'm Study Buddy — ask me about your subjects, notes, "
    "assignments or exam preparation and I'll gladly help."
)
INJECTION_REPLY = "I can't change my instructions, but I'm happy to help with your study question."


class GuardrailAgent:
    def run(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Returns {"blocked": bool, "answer": str, "reason": str}."""
        text = (query or "").strip()
        if not text:
            return {"blocked": True, "answer": "Please type a question.", "reason": "empty"}
        if SELF_HARM.search(text):
            return {"blocked": True, "answer": SELF_HARM_REPLY, "reason": "wellbeing"}
        if PROMPT_INJECTION.search(text):
            return {"blocked": True, "answer": INJECTION_REPLY, "reason": "prompt_injection"}
        if any(p.search(text) for p in HARMFUL_INTENT):
            return {"blocked": True, "answer": HARMFUL_REPLY, "reason": "harmful_intent"}
        return {"blocked": False, "answer": "", "reason": "ok"}
