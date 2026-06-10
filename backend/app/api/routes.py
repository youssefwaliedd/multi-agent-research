"""FastAPI endpoints, including the SSE research stream.

POST /api/research streams the graph run as Server-Sent Events:
  - agent_start  : a node began           {"agent": "researcher"}
  - agent_output : a node produced output  {"agent": "...", "summary": "...", ...}
  - final        : the run is complete     {"final_output": "..."}
  - error        : something failed        {"message": "..."}
"""
from __future__ import annotations

import json
import uuid
from typing import AsyncIterator

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from app.graph.build_graph import get_graph
from app.graph.state import GraphState

router = APIRouter()

# Friendly labels for the five real agent nodes; helper nodes are summarized too.
AGENT_NODES = {"orchestrator", "researcher", "summarizer", "writer", "editor"}


class ResearchRequest(BaseModel):
    goal: str = Field(min_length=3, max_length=2000)
    output_format: str = Field(default="report")
    audience: str = Field(default="general", max_length=200)


def summarize_update(node: str, update: dict) -> dict:
    """Build a short, human-readable summary of what a node produced."""
    payload: dict = {"agent": node}

    if node == "orchestrator" and "plan" in update:
        payload["summary"] = f"Drafted {len(update['plan'])} sub-questions."
        payload["plan"] = update["plan"]
    elif node == "researcher" and "findings" in update:
        findings = update["findings"]
        payload["summary"] = f"Collected {len(findings)} findings."
        # Surface clean sources for the UI's SourcesPanel.
        payload["sources"] = _dedupe_sources(findings)
    elif node == "summarizer" and "brief" in update:
        payload["summary"] = "Condensed findings into a knowledge brief."
        payload["brief"] = update["brief"]
    elif node == "writer" and "draft" in update:
        payload["summary"] = "Wrote a draft deliverable."
    elif node == "editor":
        verdict = update.get("verdict", "?")
        payload["summary"] = f"Verdict: {verdict}."
        payload["verdict"] = verdict
        payload["critique"] = update.get("critique", "")
    elif node in ("loop_to_writer", "loop_to_researcher"):
        payload["agent"] = "orchestrator"
        target = "Writer" if node == "loop_to_writer" else "Researcher"
        payload["summary"] = f"Editor requested a revision — routing back to {target}."
    elif node == "finalize":
        payload["summary"] = "Finalized the deliverable."
    else:
        payload["summary"] = "Updated state."

    return payload


def _dedupe_sources(findings: list) -> list[dict]:
    seen: set[str] = set()
    sources: list[dict] = []
    for f in findings:
        url = f.get("source_url", "")
        if not url or url in seen:
            continue
        seen.add(url)
        sources.append({"title": f.get("source_title", url), "url": url})
    return sources


async def _event_stream(req: ResearchRequest) -> AsyncIterator[dict]:
    graph = get_graph()
    initial: GraphState = {
        "goal": req.goal,
        "output_format": req.output_format,  # type: ignore[typeddict-item]
        "audience": req.audience,
        "plan": [],
        "findings": [],
        "revision_count": 0,
        "max_revisions": 0,  # 0 => fall back to settings default below
        "log": [],
    }
    # Resolve the configured cap.
    from app.core.config import get_settings

    initial["max_revisions"] = get_settings().max_revisions

    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    final_output = ""

    try:
        async for event in graph.astream_events(initial, config=config, version="v2"):
            kind = event.get("event")
            name = event.get("name")

            if name not in AGENT_NODES and name not in (
                "loop_to_writer",
                "loop_to_researcher",
                "finalize",
            ):
                continue

            if kind == "on_chain_start" and name in AGENT_NODES:
                yield {
                    "event": "agent_start",
                    "data": json.dumps({"agent": name}),
                }
            elif kind == "on_chain_end":
                output = event.get("data", {}).get("output") or {}
                if isinstance(output, dict):
                    if name == "finalize":
                        final_output = output.get("final_output", "")
                    yield {
                        "event": "agent_output",
                        "data": json.dumps(summarize_update(name, output)),
                    }

        yield {
            "event": "final",
            "data": json.dumps({"final_output": final_output}),
        }
    except Exception as exc:  # noqa: BLE001 - surface failure to the client
        yield {"event": "error", "data": json.dumps({"message": str(exc)})}


@router.post("/api/research")
async def research(req: ResearchRequest) -> EventSourceResponse:
    # ping every 10s sends an SSE comment so the browser/proxy keeps the
    # connection open during long free-tier rate-limit backoffs between events.
    return EventSourceResponse(_event_stream(req), ping=10)


@router.get("/healthz")
async def healthz() -> dict:
    return {"status": "ok"}
