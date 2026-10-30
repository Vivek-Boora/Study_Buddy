import { useEffect, useRef, useState } from "react";
import { ArrowUp, BookOpen } from "lucide-react";
import { MODES } from "../constants.js";

export default function Composer({ mode, setMode, useNotes, setUseNotes, hasDocs, busy, onSend, prefill }) {
  const [text, setText] = useState("");
  const area = useRef(null);

  useEffect(() => {
    if (prefill) {
      setText(prefill.text);
      area.current?.focus();
    }
  }, [prefill]);

  useEffect(() => {
    const el = area.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 200) + "px";
    el.style.overflowY = el.scrollHeight > 200 ? "auto" : "hidden";
  }, [text]);

  const send = () => {
    const q = text.trim();
    if (!q || busy) return;
    onSend(q);
    setText("");
  };

  return (
    <div className="composer">
      <div className="modes" role="radiogroup" aria-label="Learning mode">
        {MODES.map((m) => (
          <button
            key={m.id}
            role="radio"
            aria-checked={mode === m.id}
            className={`mode ${mode === m.id ? "is-on" : ""}`}
            onClick={() => setMode(m.id)}
            title={m.hint}
          >
            {m.label}
          </button>
        ))}
      </div>
      <div className="composer__box">
        <textarea
          ref={area}
          rows={1}
          value={text}
          placeholder={hasDocs ? "Ask about your notes…" : "Ask anything — or upload notes for cited answers"}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              send();
            }
          }}
          aria-label="Your question"
        />
        <div className="composer__row">
          <button
            className={`toggle ${useNotes && hasDocs ? "is-on" : ""}`}
            onClick={() => setUseNotes(!useNotes)}
            disabled={!hasDocs}
            aria-pressed={useNotes && hasDocs}
            title={hasDocs ? "Search your notes first" : "Upload notes to enable"}
          >
            <BookOpen size={15} /> {useNotes && hasDocs ? "Using my notes" : "Notes off"}
          </button>
          <span className="composer__hint">{MODES.find((m) => m.id === mode)?.hint}</span>
          <button className="send" onClick={send} disabled={!text.trim() || busy} aria-label="Send">
            <ArrowUp size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}
