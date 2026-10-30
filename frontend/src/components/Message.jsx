import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import { ROUTE_LABEL, MODES } from "../constants.js";

// [S1] / [S1, S2] -> markdown links the renderer turns into highlighter chips.
function linkCitations(text) {
  return (text || "")
    .replace(/<br\s*\/?>/gi, " · ") // models put <br> inside table cells; raw HTML isn't rendered
    .replace(/\[(S\d+(?:\s*,\s*S\d+)*)\]/g, (_, group) =>
    group.split(/\s*,\s*/).map((tag) => `[${tag}](#cite-${tag})`).join(" ")
  );
}

export default function Message({ msg, selected, onSelect, hoverCite, setHoverCite }) {
  if (msg.role === "user") {
    return (
      <div className="msg msg--user">
        <p>{msg.content}</p>
      </div>
    );
  }
  const meta = msg.meta || {};
  const mode = MODES.find((m) => m.id === meta.mode);
  const hasSources = (meta.citations || []).length > 0;

  return (
    <article
      className={`msg msg--bot ${selected ? "is-selected" : ""} ${msg.error ? "is-error" : ""}`}
      onClick={onSelect}
    >
      <div className="prose">
        <ReactMarkdown
          remarkPlugins={[remarkGfm, remarkMath]}
          rehypePlugins={[rehypeKatex]}
          components={{
            a({ href, children }) {
              if (href?.startsWith("#cite-")) {
                const tag = href.slice(6);
                return (
                  <mark
                    className={`cite ${hoverCite === tag && selected ? "is-hot" : ""}`}
                    onMouseEnter={() => { onSelect(); setHoverCite(tag); }}
                    onMouseLeave={() => setHoverCite(null)}
                  >
                    {tag}
                  </mark>
                );
              }
              return <a href={href} target="_blank" rel="noreferrer">{children}</a>;
            },
          }}
        >
          {linkCitations(msg.content)}
        </ReactMarkdown>
      </div>
      {meta.route && (
        <footer className="msg__meta">
          <span className={`tag tag--${meta.route}`}>{ROUTE_LABEL[meta.route] || meta.route}</span>
          {mode && !["smalltalk", "blocked"].includes(meta.route) && <span className="tag">{mode.label}</span>}
          {hasSources && <span className="tag">{meta.citations.length} source{meta.citations.length > 1 ? "s" : ""}</span>}
          {meta.elapsed_sec != null && <span className="tag tag--quiet">{meta.elapsed_sec}s</span>}
          {meta.corrections?.length > 0 && <span className="tag tag--quiet">fixed: {meta.corrections.join(", ")}</span>}
        </footer>
      )}
    </article>
  );
}
