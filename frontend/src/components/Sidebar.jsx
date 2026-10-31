import { useRef, useState } from "react";
import { FileText, Loader2, MessageSquare, Plus, Trash2, Upload, X } from "lucide-react";

export default function Sidebar({
  docs, conversations, activeId, uploading, onNewChat, onOpen, onDeleteChat, onUpload, onDeleteDoc,
  selectedSources, onToggleSource, open, onClose,
}) {
  const input = useRef(null);
  const [drag, setDrag] = useState(false);

  const drop = (e) => {
    e.preventDefault();
    setDrag(false);
    if (e.dataTransfer.files?.length) onUpload([...e.dataTransfer.files]);
  };

  return (
    <aside className={`rail ${open ? "is-open" : ""}`} aria-label="Chats and notes">
      <div className="rail__brand">
        <span className="logo" aria-hidden="true"><span /></span>
        <span className="rail__name">Study&nbsp;Buddy</span>
        <button className="icon-btn rail__close" onClick={onClose} aria-label="Close menu"><X size={18} /></button>
      </div>

      <button className="btn btn--ink" onClick={onNewChat}><Plus size={16} /> New chat</button>

      <section className="rail__section">
        <h2 className="eyebrow">Your notes</h2>
        <div
          className={`drop ${drag ? "is-drag" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
          onDragLeave={() => setDrag(false)}
          onDrop={drop}
          onClick={() => input.current?.click()}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && input.current?.click()}
        >
          {uploading ? <Loader2 size={18} className="spin" /> : <Upload size={18} />}
          <span>{uploading ? `Indexing ${uploading}…` : "Drop PDF, DOCX, TXT or click to upload"}</span>
          <input
            ref={input} type="file" multiple hidden accept=".pdf,.docx,.txt,.md"
            onChange={(e) => { onUpload([...e.target.files]); e.target.value = ""; }}
          />
        </div>

        {docs.length > 0 && (
          <p className="rail__hint">
            {selectedSources.length ? `Searching ${selectedSources.length} of ${docs.length}` : "Searching all notes"} · tap to focus
          </p>
        )}
        <ul className="doclist">
          {docs.map((d) => {
            const on = selectedSources.includes(d.filename);
            return (
              <li key={d.filename} className={`doc ${on ? "is-on" : ""}`}>
                <button className="doc__main" onClick={() => onToggleSource(d.filename)} aria-pressed={on}>
                  <FileText size={16} />
                  <span className="doc__name" title={d.filename}>{d.filename}</span>
                  {d.shared ? <span className="badge badge--dark" title="Shared with everyone; read-only">Library</span>
                    : <span className="doc__meta">{d.chunks}</span>}
                </button>
                {!d.shared && (
                  <button className="icon-btn doc__del" onClick={() => onDeleteDoc(d.filename)} aria-label={`Remove ${d.filename}`}>
                    <Trash2 size={14} />
                  </button>
                )}
              </li>
            );
          })}
        </ul>
      </section>

      <section className="rail__section rail__section--grow">
        <h2 className="eyebrow">Recent chats</h2>
        {conversations.length === 0 && <p className="rail__hint">Your chats will appear here.</p>}
        <ul className="chatlist">
          {conversations.map((c) => (
            <li key={c.conversation_id} className={`chat ${c.conversation_id === activeId ? "is-active" : ""}`}>
              <button className="chat__main" onClick={() => onOpen(c.conversation_id)}>
                <MessageSquare size={14} />
                <span>{c.title}</span>
              </button>
              <button className="icon-btn chat__del" onClick={() => onDeleteChat(c.conversation_id)} aria-label="Delete chat">
                <Trash2 size={14} />
              </button>
            </li>
          ))}
        </ul>
      </section>
    </aside>
  );
}
