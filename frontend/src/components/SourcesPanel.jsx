import { IconLink } from "./Icons.jsx";

function hostOf(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

export default function SourcesPanel({ sources }) {
  return (
    <section className="panel">
      <div className="panel-head">
        <h2>
          <IconLink /> Sources
        </h2>
        {sources.length > 0 && <span className="badge">{sources.length}</span>}
      </div>

      {sources.length === 0 ? (
        <p className="muted">Citations collected by the Researcher will appear here.</p>
      ) : (
        <ul className="sources">
          {sources.map((s, i) => (
            <li key={s.url} className="source-item">
              <span className="src-num">{i + 1}</span>
              <a href={s.url} target="_blank" rel="noopener noreferrer">
                <span className="src-title">{s.title || s.url}</span>
                <span className="src-host">{hostOf(s.url)}</span>
              </a>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
