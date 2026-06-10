import { AGENT_ICONS, IconCheck, IconSpinner, IconLoop } from "./Icons.jsx";

const LABELS = {
  orchestrator: "Orchestrator",
  researcher: "Researcher",
  summarizer: "Summarizer",
  writer: "Writer",
  editor: "Editor / Critic",
};

const ROLE = {
  orchestrator: "Plans sub-questions & routes the loop",
  researcher: "Searches the web for structured findings",
  summarizer: "Condenses findings into a brief",
  writer: "Drafts the cited deliverable",
  editor: "Reviews & decides the verdict",
};

function StateGlyph({ status }) {
  if (status === "done") return <IconCheck />;
  if (status === "running") return <IconSpinner />;
  return null;
}

export default function AgentTimeline({ agents, statuses, events }) {
  const latest = {};
  for (const ev of events) {
    if (ev.kind === "output" && ev.summary) latest[ev.agent] = ev.summary;
  }

  const revisionNotes = events.filter(
    (e) => e.kind === "output" && e.summary?.startsWith("Editor requested a revision")
  );

  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Agent collaboration trace</h2>
      </div>

      <ol className="timeline">
        {agents.map((a, i) => {
          const status = statuses[a] || "waiting";
          const AgentIcon = AGENT_ICONS[a];
          return (
            <li key={a} className={`tl-item ${status}`}>
              <div className="tl-rail">
                <span className="tl-node">
                  <AgentIcon />
                  <span className="tl-state" aria-label={status}>
                    <StateGlyph status={status} />
                  </span>
                </span>
                {i < agents.length - 1 && <span className="tl-line" />}
              </div>

              <div className="tl-body">
                <div className="tl-top">
                  <span className="tl-name">{LABELS[a]}</span>
                  <span className={`chip ${status}`}>{status}</span>
                </div>
                <div className="tl-role">{ROLE[a]}</div>
                {latest[a] && <div className="tl-summary">{latest[a]}</div>}
              </div>
            </li>
          );
        })}
      </ol>

      {revisionNotes.length > 0 && (
        <div className="revisions">
          <h3>
            <IconLoop /> Feedback loop
          </h3>
          {revisionNotes.map((r, i) => (
            <div key={i} className="revision-note">
              {r.summary}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
