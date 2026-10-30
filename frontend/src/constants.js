export const MODES = [
  { id: "standard", label: "Standard", hint: "Clear, structured explanation" },
  { id: "easy", label: "Easy", hint: "Beginner-friendly, with analogies" },
  { id: "exam", label: "Exam prep", hint: "Key points + likely questions" },
  { id: "three_level", label: "3-Level", hint: "Basic → intermediate → advanced" },
  { id: "quiz", label: "Quiz me", hint: "5 MCQs with an answer key" },
];

// Order in which the LangGraph nodes are drawn in the margin.
export const PIPELINE = [
  { id: "preprocess", label: "Preprocess", detail: "Clean the question, fix study typos" },
  { id: "guardrail", label: "Guardrail", detail: "Safety check, choose a route" },
  { id: "smalltalk", label: "Small talk", detail: "Quick friendly reply", branch: "chat" },
  { id: "retrieve", label: "Retrieve", detail: "Search your notes in Chroma", branch: "notes" },
  { id: "rerank", label: "Rerank", detail: "Vector + keyword score", branch: "notes" },
  { id: "generate_rag", label: "Answer from notes", detail: "Grounded, with citations", branch: "notes" },
  { id: "generate_general", label: "General answer", detail: "From the model's knowledge", branch: "general" },
  { id: "finalize", label: "Finalize", detail: "Save to chat memory" },
];

// Likely path while waiting for a response (actual trace replaces it on arrival).
export const PENDING_PATH = ["preprocess", "guardrail", "retrieve", "rerank", "generate_rag"];

export const ROUTE_LABEL = {
  documents: "From your notes",
  general: "General knowledge",
  smalltalk: "Chat",
  blocked: "Guardrail",
};
