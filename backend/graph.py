"""
Study Buddy agent workflow as a LangGraph StateGraph.

                     ┌──────────────┐
          START ───► │  preprocess  │  typo fixes (PersonalizationAgent)
                     └──────┬───────┘
                     ┌──────▼───────┐
                     │  guardrail   │  safety screen (GuardrailAgent)
                     └──────┬───────┘
         blocked ┌──────────┼──────────────┬──────────────┐
                 │     smalltalk        documents        general
                 │          │               │              │
                 │   ┌──────▼─────┐  ┌──────▼─────┐        │
                 │   │ smalltalk  │  │  retrieve  │ Chroma │
                 │   └──────┬─────┘  └──────┬─────┘        │
                 │          │        ┌──────▼─────┐        │
                 │          │        │   rerank   │        │
                 │          │        └──────┬─────┘        │
                 │          │      relevant │ not relevant │
                 │          │        ┌──────▼─────┐  ┌─────▼──────────┐
                 │          │        │generate_rag│  │generate_general│
                 │          │        └──────┬─────┘  └─────┬──────────┘
                 │          └───────────────┼──────────────┘
                 │                   ┌──────▼─────┐
                 └─────────────────► │  finalize  │ ──► END
                                     └────────────┘

Conversation memory is kept per (student, chat) thread by a SQLite checkpointer.
"""
import sqlite3
import time
from typing import Annotated, Any, Dict, Iterator, List, Literal, Optional, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from agents.academic_agent import GENERIC_QUERY, AcademicAgent, citations_for
from agents.guardrail_agent import GuardrailAgent
from agents.personalization_agent import PersonalizationAgent
from agents.reranker_agent import RerankerAgent, is_admin
from backend.chroma_manager import chroma_manager
from backend.config import HISTORY_TURNS, MEMORY_DB, RELEVANCE_THRESHOLD, TOP_K

class StudyState(TypedDict, total=False):
    messages: Annotated[List[AnyMessage], add_messages]  # persisted chat memory
    user_id: str
    question: str
    query: str
    search_query: str
    corrections: List[str]
    mode: str
    use_documents: bool
    sources: Optional[List[str]]
    route: str
    guard: str            # the guardrail's category for this turn
    blocked: bool
    chunks: List[Dict[str, Any]]
    answer: str
    citations: List[Dict[str, Any]]
    trace: List[str]
    started_at: float


guardrail = GuardrailAgent()
personalizer = PersonalizationAgent()
reranker = RerankerAgent()
_academic: Optional[AcademicAgent] = None


def academic() -> AcademicAgent:
    # Built lazily so the API can start (and report a clear error) without a GROQ key.
    global _academic
    if _academic is None:
        _academic = AcademicAgent()
    return _academic


def _history(state: StudyState) -> List[AnyMessage]:
    msgs = state.get("messages", [])[:-1]  # exclude the current question
    return msgs[-HISTORY_TURNS * 2:]


# ---------------- nodes ---------------- #
def preprocess(state: StudyState) -> Dict[str, Any]:
    pre = personalizer.preprocess_query(state["question"])
    return {
        "query": pre["processed_query"],
        "corrections": pre["corrections"],
        "messages": [HumanMessage(content=state["question"])],
        # reset per-turn fields (the checkpoint carries the previous turn's values)
        "chunks": [], "citations": [], "answer": "", "blocked": False, "search_query": "",
        "trace": ["preprocess"], "started_at": time.time(),
    }


def guardrail_node(state: StudyState) -> Dict[str, Any]:
    # An LLM classifier decides: study / smalltalk / off_topic / harmful / prompt_injection / self_harm
    result = guardrail.run(state["query"], history=_history(state))
    if result["blocked"]:
        route = "blocked"
    elif result["category"] == "smalltalk":
        route = "smalltalk"
    else:
        route = _choose_route(state)
    return {
        "blocked": result["blocked"],
        "answer": result["answer"],
        "route": route,
        "guard": result["category"],
        "trace": state["trace"] + ["guardrail"],
    }


def _choose_route(state: StudyState) -> str:
    if state.get("use_documents", True) and chroma_manager.has_documents(state["user_id"]):
        return "documents"
    return "general"


def smalltalk_node(state: StudyState) -> Dict[str, Any]:
    return {"answer": academic().smalltalk(state["query"], _history(state)),
            "trace": state["trace"] + ["smalltalk"]}


QUIZ_TOP_K, QUIZ_KEEP = 10, 6   # a quiz should draw on more of the notes than a single answer


def retrieve(state: StudyState) -> Dict[str, Any]:
    search_query = academic().condense(state["query"], _history(state))
    sources = state.get("sources") or None
    if search_query.strip().strip("'\"") == GENERIC_QUERY:
        # No topic named: a vector search has nothing to match, so take content from across the notes.
        sample = [c for c in chroma_manager.sample_chunks(state["user_id"], n=40, sources=sources)
                  if not is_admin(c["content"])]
        keep = QUIZ_KEEP if state.get("mode") == "quiz" else TOP_K
        step = max(1, len(sample) // keep)
        return {"search_query": "(whole notes)", "chunks": sample[::step][:keep],
                "trace": state["trace"] + ["retrieve"]}
    top_k = QUIZ_TOP_K if state.get("mode") == "quiz" else TOP_K
    result = chroma_manager.query_user_collection(state["user_id"], search_query, top_k=top_k, sources=sources)
    return {"search_query": search_query, "chunks": result.get("results", []),
            "trace": state["trace"] + ["retrieve"]}


def rerank(state: StudyState) -> Dict[str, Any]:
    if state.get("search_query") == "(whole notes)":     # sampled across the notes: already chosen
        return {"chunks": state.get("chunks", []), "trace": state["trace"] + ["rerank"]}
    keep = QUIZ_KEEP if state.get("mode") == "quiz" else None
    ranked = reranker.rerank_chunks(state["search_query"], state.get("chunks", []), keep=keep)
    relevant = [c for c in ranked if c["similarity_score"] >= RELEVANCE_THRESHOLD]
    return {"chunks": relevant, "trace": state["trace"] + ["rerank"]}


def generate_rag(state: StudyState) -> Dict[str, Any]:
    chunks = state["chunks"]
    answer = academic().answer_from_documents(
        state["query"], chunks, _history(state), personalizer.mode_instruction(state.get("mode", "standard")))
    if state.get("mode") == "quiz":
        answer = academic().review_quiz(answer, chunks)    # second pass: fix wrong keys / ambiguous options
    return {"answer": answer, "citations": citations_for(chunks), "route": "documents",
            "trace": state["trace"] + ["generate_rag"]}


def generate_general(state: StudyState) -> Dict[str, Any]:
    note = ""
    if state.get("route") == "documents":  # came here because retrieval found nothing relevant
        note = ("The student's uploaded notes did not contain this topic. Start your answer with one short "
                "line: '_Not found in your uploaded notes — answering from general knowledge._'")
    answer = academic().answer_general(
        state["query"], _history(state), personalizer.mode_instruction(state.get("mode", "standard")), note)
    if state.get("mode") == "quiz":
        answer = academic().review_quiz(answer)
    return {"answer": answer, "route": "general", "trace": state["trace"] + ["generate_general"]}


def finalize(state: StudyState) -> Dict[str, Any]:
    return {"messages": [AIMessage(content=state.get("answer", ""))], "trace": state["trace"] + ["finalize"]}


# ---------------- edges ---------------- #
def after_guardrail(state: StudyState) -> Literal["finalize", "smalltalk", "retrieve", "generate_general"]:
    return {"blocked": "finalize", "smalltalk": "smalltalk",
            "documents": "retrieve"}.get(state["route"], "generate_general")


def after_rerank(state: StudyState) -> Literal["generate_rag", "generate_general"]:
    return "generate_rag" if state.get("chunks") else "generate_general"


def build_graph(checkpointer=None):
    g = StateGraph(StudyState)
    g.add_node("preprocess", preprocess)
    g.add_node("guardrail", guardrail_node)
    g.add_node("smalltalk", smalltalk_node)
    g.add_node("retrieve", retrieve)
    g.add_node("rerank", rerank)
    g.add_node("generate_rag", generate_rag)
    g.add_node("generate_general", generate_general)
    g.add_node("finalize", finalize)

    g.add_edge(START, "preprocess")
    g.add_edge("preprocess", "guardrail")
    g.add_conditional_edges("guardrail", after_guardrail)
    g.add_edge("smalltalk", "finalize")
    g.add_edge("retrieve", "rerank")
    g.add_conditional_edges("rerank", after_rerank)
    g.add_edge("generate_rag", "finalize")
    g.add_edge("generate_general", "finalize")
    g.add_edge("finalize", END)
    return g.compile(checkpointer=checkpointer)


_conn = sqlite3.connect(str(MEMORY_DB), check_same_thread=False)
memory = SqliteSaver(_conn)
study_graph = build_graph(memory)


def _inputs(user_id, question, conversation_id, mode, use_documents, sources):
    config = {"configurable": {"thread_id": f"{user_id}:{conversation_id}"}}
    state = {"user_id": user_id, "question": question, "mode": mode,
             "use_documents": use_documents, "sources": sources}
    return state, config


def run_study_graph(user_id: str, question: str, conversation_id: str, mode: str = "standard",
                    use_documents: bool = True, sources: Optional[List[str]] = None) -> Dict[str, Any]:
    state, config = _inputs(user_id, question, conversation_id, mode, use_documents, sources)
    return _result(study_graph.invoke(state, config), mode)


def stream_study_graph(user_id: str, question: str, conversation_id: str, mode: str = "standard",
                       use_documents: bool = True, sources: Optional[List[str]] = None) -> Iterator[Dict[str, Any]]:
    """Yields {"type": "start"|"done", "node", ...} as each LangGraph node actually runs, then the result."""
    state, config = _inputs(user_id, question, conversation_id, mode, use_documents, sources)
    started: Dict[str, float] = {}
    for event in study_graph.stream(state, config, stream_mode="debug"):
        kind, payload = event.get("type"), event.get("payload", {})
        if kind == "task":
            started[payload["name"]] = time.time()
            yield {"type": "start", "node": payload["name"]}
        elif kind == "task_result":
            if payload.get("error"):
                raise RuntimeError(payload["error"])
            t0 = started.get(payload["name"], time.time())
            yield {"type": "done", "node": payload["name"], "ms": int((time.time() - t0) * 1000)}
    yield {"type": "result", **_result(study_graph.get_state(config).values, mode)}


def _result(final: Dict[str, Any], mode: str) -> Dict[str, Any]:
    return {
        "answer": final.get("answer", ""),
        "citations": final.get("citations", []),
        "route": final.get("route"),
        "blocked": final.get("blocked", False),
        "guard": final.get("guard"),
        "corrected_query": final.get("query") if final.get("corrections") else None,
        "corrections": final.get("corrections", []),
        "search_query": final.get("search_query") or None,
        "trace": final.get("trace", []),
        "mode": mode,
        "elapsed_sec": round(time.time() - final.get("started_at", time.time()), 2),
    }


def forget_conversation(user_id: str, conversation_id: str) -> None:
    memory.delete_thread(f"{user_id}:{conversation_id}")
