import { useEffect, useRef } from "react";
import { X } from "lucide-react";
import { PIPELINE } from "../constants.js";

export function Pipeline({ trace, pendingStep }) {
  const visited = new Set(trace || []);
  const order = (trace || []);
  return (
    <ol className="pipe" aria-label="LangGraph steps">
      {PIPELINE.map((n) => {
        const pending = pendingStep != null;
        const isRunning = pending && pendingStep === n.id;
        const done = pending ? false : visited.has(n.id);
        const step = order.indexOf(n.id);
        return (
          <li
            key={n.id}
            className={`pipe__node ${done ? "is-done" : ""} ${isRunning ? "is-running" : ""} ${n.branch ? "is-branch" : ""}`}
          >
            <span className="pipe__dot" aria-hidden="true">{done ? step + 1 : ""}</span>
            <span className="pipe__text">
              <span className="pipe__label">{n.label}</span>
              <span className="pipe__detail">{n.detail}</span>
            </span>
          </li>
        );
      })}
    </ol>
  );
}

export default function Margin({ msg, pendingStep, hoverCite, setHoverCite, open, onClose }) {
  const cites = msg?.meta?.citations || [];
  const refs = useRef({});

  useEffect(() => {
    if (hoverCite && refs.current[hoverCite]) {
      refs.current[hoverCite].scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }, [hoverCite]);

  return (
    <aside className={`margin ${open ? "is-open" : ""}`} aria-label="Sources and pipeline">
      <button className="icon-btn margin__close" onClick={onClose} aria-label="Close sources"><X size={18} /></button>

      <section>
        <h2 className="eyebrow">Margin notes</h2>
        {pendingStep != null ? (
          <p className="margin__empty">Looking through your notes…</p>
        ) : cites.length === 0 ? (
          <p className="margin__empty">
            {msg ? "This answer didn't use your notes." : "Sources from your notes show up here, linked to the highlighted tags in each answer."}
          </p>
        ) : (
          <ul className="sources">
            {cites.map((c) => (
              <li
                key={c.tag}
                ref={(el) => (refs.current[c.tag] = el)}
                className={`source ${hoverCite === c.tag ? "is-hot" : ""}`}
                onMouseEnter={() => setHoverCite(c.tag)}
                onMouseLeave={() => setHoverCite(null)}
              >
                <div className="source__head">
                  <mark className="cite">{c.tag}</mark>
                  <span className="source__file" title={c.source_file}>{c.source_file}</span>
                  {c.page ? <span className="source__page">p.{c.page}</span> : null}
                </div>
                <p className="source__snippet">{c.snippet}…</p>
                <div className="meter" aria-label={`Relevance ${Math.round((c.score || 0) * 100)}%`}>
                  <span style={{ width: `${Math.min(100, Math.round((c.score || 0) * 100))}%` }} />
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <h2 className="eyebrow">How it was answered</h2>
        <Pipeline trace={msg?.meta?.trace} pendingStep={pendingStep} />
      </section>
    </aside>
  );
}
