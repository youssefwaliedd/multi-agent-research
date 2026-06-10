import { useState } from "react";
import { IconSparkle, IconSpinner, IconArrow } from "./Icons.jsx";

const FORMATS = [
  { value: "report", label: "Report" },
  { value: "comparison", label: "Comparison" },
  { value: "brief", label: "Brief" },
  { value: "article", label: "Article" },
];

export default function GoalForm({ onSubmit, running }) {
  const [goal, setGoal] = useState(
    "Compare the leading vector databases for a RAG product"
  );
  const [outputFormat, setOutputFormat] = useState("comparison");
  const [audience, setAudience] = useState("a technical engineering team");

  function submit(e) {
    e.preventDefault();
    if (!goal.trim() || running) return;
    onSubmit({ goal: goal.trim(), output_format: outputFormat, audience: audience.trim() });
  }

  return (
    <form className="goal-form" onSubmit={submit}>
      <label className="field" htmlFor="goal">
        <span className="field-label">
          <IconSparkle />
          Research goal
        </span>
        <textarea
          id="goal"
          rows={2}
          value={goal}
          onChange={(e) => setGoal(e.target.value)}
          placeholder="e.g. Compare the leading vector databases for a RAG product"
        />
      </label>

      <div className="field-row">
        <label className="field" htmlFor="format">
          <span className="field-label">Output format</span>
          <div className="select-wrap">
            <select
              id="format"
              value={outputFormat}
              onChange={(e) => setOutputFormat(e.target.value)}
            >
              {FORMATS.map((f) => (
                <option key={f.value} value={f.value}>
                  {f.label}
                </option>
              ))}
            </select>
          </div>
        </label>

        <label className="field grow" htmlFor="audience">
          <span className="field-label">Audience</span>
          <input
            id="audience"
            type="text"
            value={audience}
            onChange={(e) => setAudience(e.target.value)}
            placeholder="e.g. a technical engineering team"
          />
        </label>

        <button type="submit" className="run-btn" disabled={running}>
          {running ? (
            <>
              <IconSpinner /> Researching
            </>
          ) : (
            <>
              Run research <IconArrow />
            </>
          )}
        </button>
      </div>
    </form>
  );
}
