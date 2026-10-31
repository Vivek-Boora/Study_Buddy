"""LangChain LLM factory and shared prompt chains (Groq-hosted models)."""
from functools import lru_cache

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq

from backend.config import GROQ_API_KEY, GROQ_FAST_MODEL, GROQ_MODEL


class LLMNotConfigured(RuntimeError):
    pass


@lru_cache(maxsize=4)
def get_llm(model_name: str = GROQ_MODEL, temperature: float = 0.3) -> ChatGroq:
    if not GROQ_API_KEY:
        raise LLMNotConfigured("GROQ_API_KEY is not set. Add it to the .env file.")
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=model_name,
        temperature=temperature,
        max_tokens=4096,
        max_retries=2,
        timeout=60,
    )


def get_fast_llm() -> ChatGroq:
    return get_llm(GROQ_FAST_MODEL, temperature=0.0)


@lru_cache(maxsize=1)
def get_review_llm() -> ChatGroq:
    """Checker for generated quizzes: the main model, deterministic, 'medium' reasoning (enough to catch wrong
    answer keys in testing), and a hard time limit so a slow check never holds up the student."""
    if not GROQ_API_KEY:
        raise LLMNotConfigured("GROQ_API_KEY is not set. Add it to the .env file.")
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=GROQ_MODEL,
        temperature=0.0,
        max_tokens=4096,
        reasoning_effort="medium",
        max_retries=0,
        timeout=15,
    )


def get_llm_chain(template: str, model_name: str = GROQ_MODEL):
    """prompt | llm | parser — a plain LCEL chain for one-off prompts."""
    return PromptTemplate.from_template(template) | get_llm(model_name) | StrOutputParser()


def simple_ai_agent(prompt: str, model_name: str = GROQ_MODEL) -> str:
    """Send a single prompt to the LLM and return text (kept for older callers)."""
    try:
        return get_llm(model_name).invoke(prompt).content
    except Exception as e:  # surfaced to the user rather than crashing the request
        return f"Error: {e}"
