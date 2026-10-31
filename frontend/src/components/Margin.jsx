import { useEffect, useRef } from "react";
import { X } from "lucide-react";
import { PIPELINE } from "../constants.js";

// live = { running: node | null, done: [node, ...], ms: {node: ms} } streamed from the backend while
// an answer is being generated; otherwise the finished answer's trace is shown.
export function Pipeline({ trace, live }) {
  const doneList = live ? live.done : trace || [];
  const visited = new Set(doneList);
  return (
    <ol className="pipe" aria-label="LangGraph steps" aria-live={live ? "polite" : "off"}>
      {PIPELINE.map((n) => {
        const isRunning = live?.running === n.id;
        const done = visited.has(n.id);
        const step = doneList.indexOf(n.id);
        const ms = live?.ms?.[n.id];
        return (
          <li
            key={n.id}
            className={`pipe__node ${done ? "is-done" : ""} ${isRunning ? "is-running" : ""} ${n.branch ? "is-branch" : ""}`}
          >
            <span className="pipe__dot" aria-hidden="true">{done ? step + 1 : ""}</span>
            <span className="pipe__text">
              <span className="pipe__label">
                {n.label}
                {ms != null && <span className="pipe__ms">{ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`}</span>}
              </span>
              <span className="pipe__detail">{isRunning ? "Running…" : n.detail}</span>
            </span>
          </li>
        );
      })}
    </ol>
  );
}

export default function Margin({ msg, live, hoverCite, setHoverCite, open, onClose }) {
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
        {live ? (
          <p className="margin__empty">
            {live.done.includes("rerank") ? "Writing the answer…" : live.done.includes("guardrail") ? "Looking through your notes…" : "Reading your question…"}
          </p>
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
                  {c.shared && <span className="badge">Library</span>}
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
        <Pipeline trace={msg?.meta?.trace} live={live} />
      </section>
    </aside>
  );
}
