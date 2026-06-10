"""Assemble the LangGraph state machine.

Linear path: orchestrator -> researcher -> summarizer -> writer -> editor.
After the editor a conditional edge routes on the verdict, capped by max_revisions.
"""
from __future__ import annotations

from functools import lru_cache

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from app.agents.editor import editor
from app.agents.orchestrator import orchestrator
from app.agents.researcher import researcher
from app.agents.summarizer import summarizer
from app.agents.writer import writer
from app.graph.state import GraphState


def route_after_editor(state: GraphState) -> str:
    """Decide the next hop from the Editor's verdict, respecting the revision cap.

    Returns one of: "approve", "revise_writing", "needs_more_research".
    The cap is enforced here so the loop can never run away.
    """
    verdict = state.get("verdict", "approve")
    revisions = state.get("revision_count", 0)
    cap = state.get("max_revisions", 2)

    if verdict == "approve" or revisions >= cap:
        return "approve"
    return verdict


def finalize(state: GraphState) -> dict:
    """Terminal node: promote the accepted draft to final_output."""
    reason = (
        "approved by editor"
        if state.get("verdict") == "approve"
        else f"revision cap ({state.get('max_revisions', 2)}) reached"
    )
    return {
        "final_output": state.get("draft", ""),
        "log": [f"Done: {reason}."],
    }


def _bump_then(target: str):
    """Wrap a node-bound increment of revision_count before re-entering a loop hop."""

    def _node(state: GraphState) -> dict:
        return {
            "revision_count": state.get("revision_count", 0) + 1,
            "log": [
                f"Loop: editor requested '{state.get('verdict')}', "
                f"returning to {target} (revision {state.get('revision_count', 0) + 1})."
            ],
        }

    return _node


def build_graph(checkpointer: MemorySaver | None = None):
    """Build and compile the research graph."""
    g = StateGraph(GraphState)

    g.add_node("orchestrator", orchestrator)
    g.add_node("researcher", researcher)
    g.add_node("summarizer", summarizer)
    g.add_node("writer", writer)
    g.add_node("editor", editor)
    g.add_node("finalize", finalize)
    # Lightweight nodes that increment the loop counter on the way back.
    g.add_node("loop_to_writer", _bump_then("writer"))
    g.add_node("loop_to_researcher", _bump_then("researcher"))

    g.set_entry_point("orchestrator")
    g.add_edge("orchestrator", "researcher")
    g.add_edge("researcher", "summarizer")
    g.add_edge("summarizer", "writer")
    g.add_edge("writer", "editor")

    g.add_conditional_edges(
        "editor",
        route_after_editor,
        {
            "approve": "finalize",
            "revise_writing": "loop_to_writer",
            "needs_more_research": "loop_to_researcher",
        },
    )
    g.add_edge("loop_to_writer", "writer")
    g.add_edge("loop_to_researcher", "researcher")
    g.add_edge("finalize", END)

    return g.compile(checkpointer=checkpointer or MemorySaver())


@lru_cache
def get_graph():
    """Cached compiled graph for the API layer."""
    return build_graph()
