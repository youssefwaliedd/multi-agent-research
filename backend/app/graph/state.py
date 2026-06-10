"""The shared LangGraph state — the contract every agent reads from and writes to.

Each agent is a ``node(state) -> dict`` that returns ONLY the keys it updates;
LangGraph merges those into the running state.
"""
from __future__ import annotations

from typing import Annotated, Literal, Optional, TypedDict

from langgraph.graph.message import add_messages

OutputFormat = Literal["report", "comparison", "brief", "article"]
Verdict = Literal["approve", "revise_writing", "needs_more_research"]


class Finding(TypedDict):
    """A single structured research finding produced by the Researcher."""

    claim: str
    detail: str
    source_url: str
    source_title: str


class GraphState(TypedDict, total=False):
    goal: str
    output_format: OutputFormat
    audience: str
    plan: list[str]                 # sub-questions from Orchestrator
    findings: list[Finding]         # from Researcher
    brief: str                      # from Summarizer
    draft: str                      # from Writer
    critique: str                   # from Editor
    verdict: Optional[Verdict]      # from Editor
    revision_count: int             # incremented each loop
    max_revisions: int              # cap, default 2
    final_output: Optional[str]
    log: Annotated[list, add_messages]  # human-readable trace of each handoff
