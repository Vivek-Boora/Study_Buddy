// Thin client for the Study Buddy FastAPI backend (proxied at /api by Vite).
const BASE = import.meta.env.VITE_API_BASE || "/api";

// No sign-in: each browser gets a stable anonymous id, kept in localStorage.
export function getUserId() {
  const KEY = "study-buddy-user";
  try {
    let id = localStorage.getItem(KEY);
    if (!id) {
      id = "u-" + crypto.randomUUID().slice(0, 12);
      localStorage.setItem(KEY, id);
    }
    return id;
  } catch {
    return "guest";
  }
}

async function call(method, path, body, isForm = false) {
  let res;
  try {
    res = await fetch(BASE + path, {
      method,
      headers: body && !isForm ? { "Content-Type": "application/json" } : undefined,
      body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
    });
  } catch {
    throw new Error("Can't reach the backend. Start it with: python start_services.py");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

const u = (id) => `/users/${encodeURIComponent(id)}`;

export const api = {
  health: () => call("GET", "/health"),
  documents: (id) => call("GET", `${u(id)}/documents`).then((d) => d.documents || []),
  upload: (id, file) => {
    const form = new FormData();
    form.append("file", file);
    return call("POST", `${u(id)}/upload`, form, true);
  },
  deleteDocument: (id, name) => call("DELETE", `${u(id)}/documents/${encodeURIComponent(name)}`),
  conversations: (id) => call("GET", `${u(id)}/conversations`).then((d) => d.conversations || []),
  messages: (id, cid) => call("GET", `${u(id)}/conversations/${cid}`).then((d) => d.messages || []),
  deleteConversation: (id, cid) => call("DELETE", `${u(id)}/conversations/${cid}`),
  chat: (id, payload) => call("POST", `${u(id)}/chat`, payload),

  // Streams newline-delimited JSON: {type:"start"|"done", node} per LangGraph node, then {type:"result"}.
  async chatStream(id, payload, onEvent) {
    let res;
    try {
      res = await fetch(`${BASE}${u(id)}/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } catch {
      throw new Error("Can't reach the backend. Start it with: python start_services.py");
    }
    if (!res.ok || !res.body) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || `Request failed (${res.status})`);
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let result = null;
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines) {
        if (!line.trim()) continue;
        const event = JSON.parse(line);
        if (event.type === "error") throw new Error(event.detail);
        if (event.type === "result") result = event;
        else onEvent(event);
      }
    }
    if (!result) throw new Error("The answer stream ended early. Please try again.");
    return result;
  },
};
