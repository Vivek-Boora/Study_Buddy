import os
import re
from typing import Dict, Any
from groq import Groq
from dotenv import load_dotenv

load_dotenv()  # 👈 ensures .env file is read

class AcademicAgent:
    def __init__(self, api_key: str = None):
        """
        Academic Agent that queries Groq LLM and structures answers
        into BASIC / INTERMEDIATE / ADVANCED levels.
        """
        # Load API key from parameter OR environment variable
        api_key = api_key or os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("Groq API key not provided. Set GROQ_API_KEY in environment.")

        self.client = Groq(api_key=api_key)

    def ask_academic(self, query: str, context: str = "") -> Dict[str, Any]:
        """
        Ask the academic agent to explain at three levels: basic, intermediate, advanced.
        """
        prompt = f"""
        You are an academic assistant. Explain the following concept at three levels:
        1. Basic — simple key points
        2. Intermediate — key steps/details
        3. Advanced — in-depth technical explanation

        Query: {query}
        Context: {context}

        Format your response as:

        BASIC:
        - point 1
        - point 2

        INTERMEDIATE:
        - point 1
        - point 2

        ADVANCED:
        - point 1
        - point 2
        """

        response = self.client.chat.completions.create(
            model="llama3-70b-8192",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )

        raw_output = response.choices[0].message.content
        return self._to_three_levels(raw_output)

    def summarize(self, text: str) -> str:
        """
        Generate a short summary of the given text.
        """
        prompt = f"Summarize the following in 3–4 bullet points:\n\n{text}"

        response = self.client.chat.completions.create(
            model="llama3-70b-8192",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )

        return response.choices[0].message.content

    def _to_three_levels(self, raw_text: str) -> Dict[str, str]:
        """
        Parse the raw LLM output into structured three levels.
        More robust against formatting variations.
        """
        sections = {"basic": "", "intermediate": "", "advanced": ""}

        # Normalize
        text = raw_text.replace("**", "").strip()

        # Regex to split into sections
        pattern = r"(BASIC|INTERMEDIATE|ADVANCED)[:\-]([\s\S]*?)(?=(BASIC|INTERMEDIATE|ADVANCED)[:\-]|$)"
        matches = re.findall(pattern, text, re.IGNORECASE)

        for match in matches:
            level = match[0].lower()
            content = match[1].strip()
            if content:
                sections[level] = content

        # Fallback if nothing parsed
        for key in sections:
            if not sections[key]:
                sections[key] = "(no key points)"

        return sections
