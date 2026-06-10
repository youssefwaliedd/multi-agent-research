import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { IconCopy, IconDownload, IconCheck, IconSpinner } from "./Icons.jsx";

export default function OutputPanel({ output, running, started }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(output);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* clipboard may be blocked; ignore */
    }
  }

  function download() {
    const blob = new Blob([output], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "research-output.md";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <section className="panel output-panel">
      <div className="panel-head output-head">
        <h2>Deliverable</h2>
        {output && (
          <div className="output-actions">
            <button onClick={copy} className="ghost-btn">
              {copied ? <IconCheck /> : <IconCopy />}
              {copied ? "Copied" : "Copy"}
            </button>
            <button onClick={download} className="ghost-btn">
              <IconDownload /> Download
            </button>
          </div>
        )}
      </div>

      {output ? (
        <div className="markdown">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{output}</ReactMarkdown>
        </div>
      ) : running || (started && !output) ? (
        <div className="output-empty">
          <span className="empty-spinner">
            <IconSpinner />
          </span>
          <p className="muted">Agents are working — your deliverable will render here.</p>
          <div className="skeleton">
            <span className="sk-line w80" />
            <span className="sk-line w100" />
            <span className="sk-line w60" />
            <span className="sk-line w90" />
          </div>
        </div>
      ) : (
        <div className="output-empty">
          <p className="muted">Run a research goal to generate a source-cited deliverable.</p>
        </div>
      )}
    </section>
  );
}
