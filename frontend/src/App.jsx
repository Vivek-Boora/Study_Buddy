import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Menu, PanelRight } from "lucide-react";
import { api, getUserId } from "./api.js";
import Sidebar from "./components/Sidebar.jsx";
import Message from "./components/Message.jsx";
import Composer from "./components/Composer.jsx";
import Margin from "./components/Margin.jsx";

const USER = getUserId();
const LAST_CHAT_KEY = "study-buddy-last-chat";

function remember(key, value) {
  try {
    if (value) localStorage.setItem(key, value);
    else localStorage.removeItem(key);
  } catch {
    /* storage unavailable: the app still works, it just won't reopen the chat */
  }
}

function recall(key) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function starters(docs) {
  if (!docs.length) {
    return [
      "Explain recursion with a simple example",
      "Difference between a process and a thread",
      "Quiz me on photosynthesis",
      "How does TCP's three-way handshake work?",
    ];
  }
  const name = docs[0].filename.replace(/\.[^.]+$/, "");
  return [
    `Summarise ${name} in 10 bullet points`,
    "What are the most important topics in my notes?",
    "Make me a 5-question quiz from my notes",
    "Explain the hardest concept in my notes simply",
  ];
}

export default function App() {
  const [docs, setDocs] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [mode, setMode] = useState("standard");
  const [useNotes, setUseNotes] = useState(true);
  const [selectedSources, setSelectedSources] = useState([]);
  const [busy, setBusy] = useState(false);
  const [live, setLive] = useState(null); // real LangGraph progress while an answer streams in
  const [selectedIdx, setSelectedIdx] = useState(null);
  const [hoverCite, setHoverCite] = useState(null);
  const [uploading, setUploading] = useState(null);
  const [toast, setToast] = useState(null);
  const [online, setOnline] = useState(null);
  const [railOpen, setRailOpen] = useState(false);
  const [marginOpen, setMarginOpen] = useState(false);
  const [prefill, setPrefill] = useState(null);
  const scroller = useRef(null);

  const notify = useCallback((text, kind = "info") => {
    setToast({ text, kind, id: Date.now() });
  }, []);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 4200);
    return () => clearTimeout(t);
  }, [toast]);

  const refresh = useCallback(async () => {
    try {
      const [d, c] = await Promise.all([api.documents(USER), api.conversations(USER)]);
      setDocs(d);
      setConversations(c);
      setOnline(true);
    } catch (e) {
      setOnline(false);
      notify(e.message, "error");
    }
  }, [notify]);

  useEffect(() => { refresh(); }, [refresh]);

  // Reopen the chat that was open before the page was refreshed.
  useEffect(() => {
    const last = recall(LAST_CHAT_KEY);
    if (last && !conversationId && conversations.some((c) => c.conversation_id === last)) {
      openConversation(last);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [conversations]);

  useEffect(() => { remember(LAST_CHAT_KEY, conversationId); }, [conversationId]);

  useEffect(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: "smooth" });
  }, [messages, busy]);

  const lastBotIdx = useMemo(() => {
    for (let i = messages.length - 1; i >= 0; i--) if (messages[i].role === "assistant") return i;
    return null;
  }, [messages]);
  const focusIdx = selectedIdx ?? lastBotIdx;
  const focusMsg = focusIdx != null ? messages[focusIdx] : null;

  const openConversation = async (cid) => {
    setRailOpen(false);
    setSelectedIdx(null);
    setConversationId(cid);
    if (!cid) { setMessages([]); return; }
    try {
      const msgs = await api.messages(USER, cid);
      setMessages(msgs.map((m) => ({ role: m.role, content: m.content, meta: m.metadata || {} })));
    } catch (e) {
      notify(e.message, "error");
    }
  };

  const send = async (question) => {
    setSelectedIdx(null);
    setMessages((m) => [...m, { role: "user", content: question }]);
    setBusy(true);
    setLive({ running: null, done: [], ms: {} });
    try {
      const r = await api.chatStream(USER, {
        message: question,
        conversation_id: conversationId,
        mode,
        use_documents: useNotes,
        sources: selectedSources.length ? selectedSources : null,
      }, (ev) => {
        setLive((s) => {
          if (!s) return s;
          if (ev.type === "start") return { ...s, running: ev.node };
          if (ev.type === "done") {
            return { running: s.running === ev.node ? null : s.running, done: [...s.done, ev.node], ms: { ...s.ms, [ev.node]: ev.ms } };
          }
          return s;
        });
      });
      setConversationId(r.conversation_id);
      const meta = {
        route: r.route, mode: r.mode, trace: r.trace, citations: r.citations,
        corrections: r.corrections, elapsed_sec: r.elapsed_sec,
      };
      setMessages((m) => [...m, { role: "assistant", content: r.answer, meta }]);
      api.conversations(USER).then(setConversations).catch(() => {});
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: e.message, meta: {}, error: true }]);
    } finally {
      setBusy(false);
      setLive(null);
    }
  };

  const upload = async (files) => {
    for (const f of files) {
      setUploading(f.name);
      try {
        const r = await api.upload(USER, f);
        notify(`Added ${f.name} — ${r.chunks_added} chunks from ${r.pages} page${r.pages > 1 ? "s" : ""}`);
      } catch (e) {
        notify(`${f.name}: ${e.message}`, "error");
      }
    }
    setUploading(null);
    refresh();
  };

  const deleteDoc = async (name) => {
    try {
      await api.deleteDocument(USER, name);
      setSelectedSources((s) => s.filter((x) => x !== name));
      notify(`Removed ${name}`);
      refresh();
    } catch (e) {
      notify(e.message, "error");
    }
  };

  const deleteChat = async (cid) => {
    try {
      await api.deleteConversation(USER, cid);
      if (cid === conversationId) openConversation(null);
      refresh();
    } catch (e) {
      notify(e.message, "error");
    }
  };

  const toggleSource = (name) =>
    setSelectedSources((s) => (s.includes(name) ? s.filter((x) => x !== name) : [...s, name]));

  const empty = messages.length === 0;

  return (
    <div className="shell">
      <Sidebar
        docs={docs} conversations={conversations} activeId={conversationId} uploading={uploading}
        onNewChat={() => openConversation(null)} onOpen={openConversation} onDeleteChat={deleteChat}
        onUpload={upload} onDeleteDoc={deleteDoc}
        selectedSources={selectedSources} onToggleSource={toggleSource}
        open={railOpen} onClose={() => setRailOpen(false)}
      />

      <main className="desk">
        <header className="topbar">
          <button className="icon-btn" onClick={() => setRailOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
          <span className="topbar__title">Study Buddy</span>
          <button className="icon-btn" onClick={() => setMarginOpen(true)} aria-label="Open sources"><PanelRight size={20} /></button>
        </header>

        <div className="thread" ref={scroller}>
          {empty ? (
            <section className="hero">
              <p className="eyebrow">
                <span className={`dot ${online === false ? "is-off" : ""}`} />
                {online === false ? "Backend offline" : docs.length ? `${docs.length} note${docs.length > 1 ? "s" : ""} ready` : "No notes yet"}
              </p>
              <h1 className="hero__title">
                What are we <span className="hl">studying</span> today?
              </h1>
              <p className="hero__lede">
                {docs.length
                  ? "Ask a question and get an answer built from your own notes, with every source marked in the margin."
                  : "Upload lecture notes, a syllabus or a textbook chapter on the left, and answers will cite the exact page."}
              </p>
              <div className="starters">
                {starters(docs).map((s) => (
                  <button key={s} className="starter" onClick={() => setPrefill({ text: s, at: Date.now() })}>
                    {s}
                  </button>
                ))}
              </div>
            </section>
          ) : (
            <div className="messages">
              {messages.map((m, i) => (
                <Message
                  key={i}
                  msg={m}
                  selected={i === focusIdx}
                  onSelect={() => m.role === "assistant" && setSelectedIdx(i)}
                  hoverCite={hoverCite}
                  setHoverCite={setHoverCite}
                />
              ))}
              {busy && (
                <div className="msg msg--bot msg--pending" aria-live="polite">
                  <span className="pencil" aria-hidden="true" /> Thinking it through…
                </div>
              )}
            </div>
          )}
        </div>

        <Composer
          mode={mode} setMode={setMode} useNotes={useNotes} setUseNotes={setUseNotes}
          hasDocs={docs.length > 0} busy={busy} onSend={send} prefill={prefill}
        />
      </main>

      <Margin
        msg={busy ? null : focusMsg} live={live}
        hoverCite={hoverCite} setHoverCite={setHoverCite}
        open={marginOpen} onClose={() => setMarginOpen(false)}
      />

      {(railOpen || marginOpen) && (
        <div className="scrim" onClick={() => { setRailOpen(false); setMarginOpen(false); }} />
      )}
      {toast && <div key={toast.id} className={`toast toast--${toast.kind}`} role="status">{toast.text}</div>}
    </div>
  );
}
