# 🎓 Study Buddy — LangChain + LangGraph AI Study Assistant

Study Buddy is a multi-agent Retrieval-Augmented Generation (RAG) tutor. Students upload their notes
(PDF / DOCX / TXT / MD) and ask questions in a chat. The answers are grounded in those notes, cite the
page they came from, and adapt to a learning mode (Standard, Easy, Exam prep, 3-Level, Quiz).

## Architecture

```
React dashboard  ──HTTP──►    FastAPI  ──►  LangGraph StateGraph
                                              preprocess → guardrail ─┬─► smalltalk ─────────────┐
                                                                      ├─► retrieve → rerank ─┬─► generate_rag ─┤
                                                                      │                      └─► generate_general ─┤
                                                                      ├─► generate_general ───────────┤
                                                                      └─► (blocked) ──────────────────┴─► finalize
```

| Layer | Technology |
|---|---|
| Agent workflow | **LangGraph** `StateGraph`, conditional edges, `SqliteSaver` checkpointer (per-chat memory) |
| LLM chains | **LangChain** LCEL (`ChatPromptTemplate | ChatGroq | StrOutputParser`), `MessagesPlaceholder` history |
| LLM | Groq — `openai/gpt-oss-120b` (answers), `openai/gpt-oss-20b` (query rewriting, small talk) |
| Ingestion | LangChain `PyPDFLoader`, `Docx2txtLoader`, `TextLoader`, `RecursiveCharacterTextSplitter` |
| Retrieval | `HuggingFaceEmbeddings` (all-MiniLM-L6-v2) + `langchain_chroma.Chroma`, one collection per student |
| Chat history | MongoDB when `MONGO_URI` is reachable, otherwise local SQLite |
| API | FastAPI |
| Frontend | React 18 + Vite, react-markdown (+ KaTeX), lucide-react |

### Agents (graph nodes)
- **PersonalizationAgent** (`agents/personalization_agent.py`): fixes common study-word typos and holds the learning-mode instructions.
- **GuardrailAgent** (`agents/guardrail_agent.py`): blocks harmful requests, prompt injection, and handles wellbeing messages safely.
- **RerankerAgent** (`agents/reranker_agent.py`): hybrid score (vector + keyword) and de-duplication of retrieved chunks.
- **AcademicAgent** (`agents/academic_agent.py`): LCEL chains for follow-up rewriting, grounded answers with `[S#]` citations, and general answers.

## Setup

Requires Python 3.10+ and Node.js 18+.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

Create `.env` in the project root:

```
GROQ_API_KEY=your_key_here
# optional
MONGO_URI=mongodb+srv://...
GROQ_MODEL=openai/gpt-oss-120b
```

## Run

```bash
python start_services.py
```

- UI: http://localhost:5173 (opens straight to the dashboard; no sign-in)
- API docs: http://localhost:8000/docs
- Graph diagram (Mermaid): http://localhost:8000/graph

## Frontend

The dashboard (`frontend/`) has three columns:
- **Rail**: new chat, upload notes (drag and drop), focus the search on chosen notes, recent chats.
- **Desk**: the conversation on graph paper, with learning-mode pills and the composer.
- **Margin notes**: sources for the selected answer. Hovering a highlighted `[S1]` tag lights up its source, and the LangGraph steps the answer went through are shown underneath.

Each browser gets an anonymous id stored in `localStorage`, so notes and chats persist without a login.

## Shared Library

Documents in the `library` Chroma collection are searched for every student alongside their own notes,
and appear in the sidebar with a **Library** badge (read-only). It currently holds the
*UG Syllabus 2022-25* (56 pages, 130 chunks). To add or re-index a document, stop the backend and run:

```bash
python scripts/add_to_library.py "path/to/file.pdf"
```

## Tests

```bash
python -m pytest tests -q
```

## Main API endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/users/{id}/upload` | Upload & index a document |
| GET / DELETE | `/users/{id}/documents[/{file}]` | List / remove documents |
| POST | `/users/{id}/chat` | Ask a question (runs the LangGraph pipeline) |
| GET / POST / DELETE | `/users/{id}/conversations[/{cid}]` | Chat history |
| GET | `/users/{id}/analytics` | Usage summary |
| GET | `/health`, `/graph` | Status, workflow diagram |
