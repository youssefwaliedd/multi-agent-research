import { useRef, useState } from "react";
import GoalForm from "./components/GoalForm.jsx";
import AgentTimeline from "./components/AgentTimeline.jsx";
import SourcesPanel from "./components/SourcesPanel.jsx";
import OutputPanel from "./components/OutputPanel.jsx";
import { IconLogo, IconWarning } from "./components/Icons.jsx";
import { streamResearch } from "./lib/api.js";

const AGENTS = ["orchestrator", "researcher", "summarizer", "writer", "editor"];

const freshStatuses = () =>
  Object.fromEntries(AGENTS.map((a) => [a, "waiting"]));

export default function App() {
  const [running, setRunning] = useState(false);
  const [statuses, setStatuses] = useState(freshStatuses());
  const [events, setEvents] = useState([]); // chronological feed incl. revisions
  const [sources, setSources] = useState([]);
  const [output, setOutput] = useState("");
  const [error, setError] = useState("");
  const [started, setStarted] = useState(false);
  const abortRef = useRef(null);

  const doneCount = Object.values(statuses).filter((s) => s === "done").length;
  const progress = started ? Math.round((doneCount / AGENTS.length) * 100) : 0;

  function reset() {
    setStatuses(freshStatuses());
    setEvents([]);
    setSources([]);
    setOutput("");
    setError("");
  }

  async function run(form) {
    reset();
    setRunning(true);
    setStarted(true);
    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await streamResearch(form, handleEvent, controller.signal);
    } catch (e) {
      if (e.name !== "AbortError") setError(e.message || String(e));
    } finally {
      setRunning(false);
      setStatuses((s) =>
        Object.fromEntries(
          Object.entries(s).map(([k, v]) => [k, v === "running" ? "done" : v])
        )
      );
    }
  }

  function handleEvent({ event, data }) {
    if (event === "agent_start") {
      const agent = data.agent;
      setStatuses((s) => ({ ...s, [agent]: "running" }));
      setEvents((e) => [...e, { kind: "start", agent }]);
    } else if (event === "agent_output") {
      const agent = data.agent;
      if (AGENTS.includes(agent)) {
        setStatuses((s) => ({ ...s, [agent]: "done" }));
      }
      if (data.sources && data.sources.length) {
        setSources((prev) => mergeSources(prev, data.sources));
      }
      setEvents((e) => [
        ...e,
        { kind: "output", agent, summary: data.summary, verdict: data.verdict },
      ]);
      if (data.summary && data.summary.startsWith("Editor requested a revision")) {
        setStatuses((s) => ({
          ...s,
          writer: "waiting",
          editor: "waiting",
          ...(data.summary.includes("Researcher")
            ? { researcher: "waiting", summarizer: "waiting" }
            : {}),
        }));
      }
    } else if (event === "final") {
      setOutput(data.final_output || "");
    } else if (event === "error") {
      setError(data.message || "Run failed.");
    }
  }

  return (
    <div className="app">
      <div className="bg-grid" aria-hidden="true" />
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark">
            <IconLogo />
          </span>
          <div className="brand-text">
            <h1>
              Multi-Agent <span className="grad">Research</span> Assistant
            </h1>
            <p className="subtitle">
              Five specialized agents — plan, research, summarize, write, critique —
              collaborate to produce a source-cited deliverable.
            </p>
          </div>
        </div>
      </header>

      <GoalForm onSubmit={run} running={running} />

      {/* Pipeline progress */}
      {started && (
        <div className="pipeline" role="status" aria-live="polite">
          <div className="pipeline-bar">
            <div
              className={`pipeline-fill ${running ? "active" : ""}`}
              style={{ width: `${progress}%` }}
            />
          </div>
          <span className="pipeline-label">
            {running ? `Working… ${doneCount}/${AGENTS.length} agents done` : `${progress}% complete`}
          </span>
        </div>
      )}

      {error && (
        <div className="error-banner" role="alert">
          <IconWarning />
          <span>{error}</span>
        </div>
      )}

      <div className="grid">
        <div className="col-left">
          <AgentTimeline agents={AGENTS} statuses={statuses} events={events} />
          <SourcesPanel sources={sources} />
        </div>
        <div className="col-right">
          <OutputPanel output={output} running={running} started={started} />
        </div>
      </div>
    </div>
  );
}

function mergeSources(prev, incoming) {
  const seen = new Set(prev.map((s) => s.url));
  const merged = [...prev];
  for (const s of incoming) {
    if (s.url && !seen.has(s.url)) {
      seen.add(s.url);
      merged.push(s);
    }
  }
  return merged;
}
