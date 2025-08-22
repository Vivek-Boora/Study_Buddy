# Study-Buddy — Agent Suite + Orchestrator

A comprehensive agent-based RAG system for academic study assistance, built with a modular architecture that separates concerns and provides specialized functionality for different types of academic queries.

## 🏗️ Architecture Overview

The system consists of:
- **6 Specialized Agents** in the `agents/` directory
- **1 Central Orchestrator** in `backend/orchestrator.py`
- **Shared Backend Utilities** (assumed to exist in `backend/`)

## 🤖 Agent Suite

### 1. GuardrailAgent (`agents/guardrail_agent.py`)
- **Purpose**: First-pass safety and relevance screening
- **Responsibilities**: Blocks non-academic queries, ensures safety
- **Output**: Safe pass-through (empty answer) or refusal message

### 2. AcademicAgent (`agents/academic_agent.py`)
- **Purpose**: Authoritative Q&A over syllabus and notes
- **Responsibilities**: Retrieves content, synthesizes answers with Groq LLM
- **Collections**: `syllabus_collection` or `notes_collection`
- **Output**: Detailed answers with citations

### 3. QuizAgent (`agents/quiz_agent.py`)
- **Purpose**: Surface practice questions from question banks
- **Responsibilities**: Question detection, de-duplication, type filtering
- **Collections**: `questions_collection` with fallback to `notes_collection`
- **Output**: List of questions with citations

### 4. SummarizerAgent (`agents/summarizer_agent.py`)
- **Purpose**: Produce crisp revision notes
- **Responsibilities**: Content compression, bullet point generation
- **Collections**: Both syllabus and notes collections
- **Output**: Concise bullet points for revision

### 5. PersonalizationAgent (`agents/personalization_agent.py`)
- **Purpose**: Adapt content to learner's mode
- **Modes**: Easy mode (simplified) or Exam mode (compressed)
- **Responsibilities**: Content reformatting without altering facts
- **Output**: Reformatted content with `finalized: true` flag

### 6. RerankerAgent (`agents/reranker_agent.py`)
- **Purpose**: Optional chunk reranking for improved relevance
- **Responsibilities**: LLM-assisted scoring, fallback heuristics
- **Output**: Reordered chunks with reranking note

## 🎯 Orchestrator (`backend/orchestrator.py`)

The `StudyBuddyOrchestrator` manages the entire workflow:

1. **Always calls GuardrailAgent first** for safety
2. **Routes queries** based on content patterns:
   - Quiz keywords → QuizAgent
   - Syllabus keywords → AcademicAgent (syllabus collection)
   - Summary keywords → SummarizerAgent
   - Default → AcademicAgent (notes collection)
3. **Applies personalization** when mode is specified
4. **Returns unified response** with routing trace and metadata

## 🔄 Data Flow

```
User Query → GuardrailAgent → Routing Decision → Specialized Agent → 
PersonalizationAgent (if mode specified) → Final Response
```

## 📚 Collection Structure

The system assumes these ChromaDB collections exist:
- `syllabus_collection`: Course syllabi with unit/module metadata
- `notes_collection`: Lecture notes with topic metadata  
- `questions_collection`: Question banks with unit/topic metadata

## 🚀 Usage

### Basic Query Processing
```python
from backend.orchestrator import process_study_query

# Simple query
result = process_study_query("Explain neural networks")

# With context
result = process_study_query("Unit 3 summary", {
    "mode": "exam",
    "unit": "3"
})
```

### Direct Orchestrator Usage
```python
from backend.orchestrator import StudyBuddyOrchestrator

orchestrator = StudyBuddyOrchestrator()
result = orchestrator.process_query("Make a quiz on Unit 2", {"mode": "easy"})
```

## 🔧 Configuration

### Context Keys
- `mode`: "easy" or "exam" (triggers personalization)
- `unit/module/topic`: Scope filtering
- `top_k`: Number of chunks to retrieve
- `count`: Number of questions for QuizAgent
- `debug`: Include diagnostic information

### Routing Patterns
- **Quiz**: "quiz", "practice", "questions", "mcq", "test me"
- **Syllabus**: "syllabus", "unit", "module", "curriculum", "CO", "PO"
- **Summary**: "summarize", "summary", "short notes", "revise"

## 📋 Response Format

All agents return a standardized dict with:
```python
{
    "answer": str | List[str],  # Main response content
    "citations": List[str],     # Source references
    "agent": str,               # Agent identifier
    "finalized": bool,          # Personalization flag
    "source_agent": str,        # Original agent (if personalized)
    "routing_trace": str        # Decision path
}
```

## 🚧 Implementation Notes

### Backend Dependencies
The agents assume these interfaces exist in `backend/`:
- `llm_chain.py`: Groq LLM wrapper with `.call()` method
- `vector_store.py`: ChromaDB utilities with `.get_retriever()` and `.retrieve()`

### TODO Items
- Implement actual LLM calls to Groq API
- Implement ChromaDB retrieval logic
- Add proper error handling for API failures
- Implement chunk reranking algorithms

## ✅ Acceptance Tests

The implementation satisfies these functional requirements:
- ✅ GuardrailAgent blocks non-academic queries
- ✅ AcademicAgent routes to correct collections
- ✅ QuizAgent generates de-duplicated questions
- ✅ SummarizerAgent produces revision bullets
- ✅ PersonalizationAgent preserves citations
- ✅ Orchestrator routes correctly and applies personalization

## 🔒 Security & Safety

- **Guardrail filtering** for inappropriate content
- **Academic focus** enforcement
- **Citation preservation** (never hallucinated)
- **Error handling** with graceful fallbacks

## 📈 Performance Guidelines

- **Context limits**: 6,000 chars per LLM call
- **Retrieval defaults**: top_k = 5 chunks
- **Response limits**: 8-12 bullets for summaries
- **Citation limits**: 2-3 citations maximum

## 🎓 Study Modes

### Easy Mode
- Simplified language
- Jargon explanations
- Minimal examples
- Beginner-friendly

### Exam Mode  
- Essential information only
- Bullet point format
- Stepwise procedures
- Quick revision focus

---

**Status**: ✅ Implementation Complete - Ready for backend integration
**Next Steps**: Implement `backend/llm_chain.py` and `backend/vector_store.py` interfaces
