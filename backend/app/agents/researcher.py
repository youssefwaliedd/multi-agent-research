"""Researcher: for each sub-question, search the web and extract structured findings.

Returns structured Finding items only — no prose. Limited to 3-5 results per
sub-question by the search wrapper.
"""
from __future__ import annotations

import json

from app.agents._helpers import invoke_json
from app.agents.prompts import RESEARCHER_PROMPT
from app.core.logging import timed_node
from app.graph.state import Finding, GraphState
from app.tools.search import search


def _covered_questions(findings: list[Finding]) -> set[str]:
    """Sub-questions already represented in findings (tracked via a sentinel key)."""
    return {f["_question"] for f in findings if "_question" in f}  # type: ignore[typeddict-item]


@timed_node("researcher")
def researcher(state: GraphState) -> dict:
    plan = state.get("plan", [])
    existing = list(state.get("findings", []))
    already = _covered_questions(existing)

    new_findings: list[Finding] = []
    for question in plan:
        if question in already:
            continue  # don't re-research on a needs_more_research loop

        results = search(question)
        if not results:
            continue

        payload = json.dumps(
            {"sub_question": question, "results": results}, ensure_ascii=False
        )
        try:
            data = invoke_json("researcher", RESEARCHER_PROMPT, payload)
            items = data.get("findings", []) if isinstance(data, dict) else []
        except ValueError:
            items = []

        for item in items:
            if not isinstance(item, dict) or not item.get("claim"):
                continue
            finding: Finding = {
                "claim": str(item.get("claim", "")).strip(),
                "detail": str(item.get("detail", "")).strip(),
                "source_url": str(item.get("source_url", "")).strip(),
                "source_title": str(item.get("source_title", "")).strip(),
            }
            finding["_question"] = question  # type: ignore[typeddict-unknown-key]
            new_findings.append(finding)

    total = len(existing) + len(new_findings)
    return {
        "findings": existing + new_findings,
        "log": [
            f"Researcher: gathered {len(new_findings)} new findings "
            f"across {len(plan)} sub-questions ({total} total)."
        ],
    }
