"""Summarizer: condense raw findings into a clean knowledge brief.

Groups by sub-question, deduplicates, and explicitly flags gaps / weak evidence.
"""
from __future__ import annotations

import json

from app.agents._helpers import invoke_text
from app.agents.prompts import SUMMARIZER_PROMPT
from app.core.logging import timed_node
from app.graph.state import GraphState


@timed_node("summarizer")
def summarizer(state: GraphState) -> dict:
    findings = state.get("findings", [])
    plan = state.get("plan", [])

    # Strip the internal _question sentinel before handing to the model.
    clean_findings = [
        {k: v for k, v in f.items() if k != "_question"} for f in findings
    ]

    payload = json.dumps(
        {
            "goal": state.get("goal", ""),
            "sub_questions": plan,
            "findings": clean_findings,
        },
        ensure_ascii=False,
    )

    if not clean_findings:
        brief = (
            "## Gaps and weak evidence\n\n"
            "No findings were collected. The research step returned no usable sources."
        )
    else:
        brief = invoke_text("summarizer", SUMMARIZER_PROMPT, payload).strip()

    return {
        "brief": brief,
        "log": [f"Summarizer: condensed {len(clean_findings)} findings into a brief."],
    }
