"""Editor / Critic: review the draft against the brief and return a verdict.

Verdict drives the conditional edge in build_graph.py:
  approve -> END, revise_writing -> writer, needs_more_research -> researcher.
"""
from __future__ import annotations

from app.agents._helpers import invoke_json
from app.agents.prompts import EDITOR_PROMPT
from app.core.logging import timed_node
from app.graph.state import GraphState

_VALID = {"approve", "revise_writing", "needs_more_research"}


@timed_node("editor")
def editor(state: GraphState) -> dict:
    user = "\n".join(
        [
            f"Output format: {state.get('output_format', 'report')}",
            f"Audience: {state.get('audience', 'general')}",
            "",
            "Knowledge brief:",
            state.get("brief", "(none)"),
            "",
            "Draft to review:",
            state.get("draft", "(none)"),
        ]
    )

    try:
        data = invoke_json("editor", EDITOR_PROMPT, user)
        verdict = data.get("verdict") if isinstance(data, dict) else None
        critique = str(data.get("critique", "")).strip() if isinstance(data, dict) else ""
    except (ValueError, AttributeError):
        verdict, critique = None, ""

    # Degrade gracefully: an unparseable verdict approves rather than looping forever.
    if verdict not in _VALID:
        verdict = "approve"
        critique = critique or "Editor output could not be parsed; approving by default."

    return {
        "verdict": verdict,
        "critique": critique,
        "log": [f"Editor: verdict = {verdict}."],
    }
