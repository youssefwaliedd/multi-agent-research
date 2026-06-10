"""Writer: turn the knowledge brief into the requested deliverable.

Produces Markdown with inline numeric references and a Sources section. On a
revision pass, incorporates the Editor's critique.
"""
from __future__ import annotations

from app.agents._helpers import invoke_text
from app.agents.prompts import WRITER_PROMPT
from app.core.logging import timed_node
from app.graph.state import GraphState


@timed_node("writer")
def writer(state: GraphState) -> dict:
    parts = [
        f"Research goal: {state.get('goal', '')}",
        f"Output format: {state.get('output_format', 'report')}",
        f"Audience: {state.get('audience', 'general')}",
        "",
        "Knowledge brief:",
        state.get("brief", "(no brief available)"),
    ]

    critique = state.get("critique")
    if critique:
        parts += [
            "",
            "This is a REVISION. Incorporate every point of the editor critique below:",
            critique,
        ]

    draft = invoke_text("writer", WRITER_PROMPT, "\n".join(parts)).strip()

    is_revision = bool(critique)
    return {
        "draft": draft,
        "log": [
            "Writer: revised the draft per editor notes."
            if is_revision
            else f"Writer: produced the first {state.get('output_format', 'report')} draft."
        ],
    }
