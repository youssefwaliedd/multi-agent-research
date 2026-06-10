"""End-to-end graph tests with the LLM and search fully mocked.

Verifies the happy path and that a forced ``revise_writing`` verdict loops back
to the Writer exactly ``max_revisions`` times before terminating.
"""
from __future__ import annotations

from app.graph.build_graph import build_graph
from app.graph.state import GraphState


def _base_state(**overrides) -> GraphState:
    state: GraphState = {
        "goal": "Compare vector databases for RAG",
        "output_format": "comparison",
        "audience": "engineers",
        "plan": [],
        "findings": [],
        "revision_count": 0,
        "max_revisions": 2,
        "log": [],
    }
    state.update(overrides)
    return state


def _wire_common(monkeypatch):
    monkeypatch.setattr(
        "app.agents.orchestrator.invoke_json", lambda *a, **k: {"plan": ["q1", "q2"]}
    )
    monkeypatch.setattr(
        "app.agents.researcher.search",
        lambda q, **k: [{"title": "T", "url": "https://x", "content": "c", "score": 1.0}],
    )
    monkeypatch.setattr(
        "app.agents.researcher.invoke_json",
        lambda *a, **k: {
            "findings": [
                {"claim": "C", "detail": "D", "source_url": "https://x", "source_title": "T"}
            ]
        },
    )
    monkeypatch.setattr("app.agents.summarizer.invoke_text", lambda *a, **k: "## Brief\ncontent")
    monkeypatch.setattr(
        "app.agents.writer.invoke_text", lambda *a, **k: "# Draft [1]\n## Sources\n[1] T"
    )


def test_happy_path_approve(monkeypatch):
    _wire_common(monkeypatch)
    monkeypatch.setattr(
        "app.agents.editor.invoke_json",
        lambda *a, **k: {"verdict": "approve", "critique": "good"},
    )

    graph = build_graph()
    config = {"configurable": {"thread_id": "t-approve"}}
    result = graph.invoke(_base_state(), config=config)

    assert result["final_output"].startswith("# Draft")
    assert result["verdict"] == "approve"
    assert result["revision_count"] == 0
    assert len(result["findings"]) == 2  # one per sub-question


def test_revision_loop_is_capped(monkeypatch):
    _wire_common(monkeypatch)
    # Editor always wants more writing — the cap must stop the loop.
    monkeypatch.setattr(
        "app.agents.editor.invoke_json",
        lambda *a, **k: {"verdict": "revise_writing", "critique": "again"},
    )

    graph = build_graph()
    config = {"configurable": {"thread_id": "t-loop"}}
    result = graph.invoke(_base_state(max_revisions=2), config=config)

    # Loops back to writer twice, then finalizes on the cap.
    assert result["revision_count"] == 2
    assert result["final_output"]  # finalized despite never being approved
    assert result["verdict"] == "revise_writing"


def test_needs_more_research_loops_to_researcher(monkeypatch):
    _wire_common(monkeypatch)
    calls = {"n": 0}

    def editor_verdict(*a, **k):
        calls["n"] += 1
        # First review asks for more research, second approves.
        if calls["n"] == 1:
            return {"verdict": "needs_more_research", "critique": "thin"}
        return {"verdict": "approve", "critique": "ok"}

    monkeypatch.setattr("app.agents.editor.invoke_json", editor_verdict)

    graph = build_graph()
    config = {"configurable": {"thread_id": "t-research"}}
    result = graph.invoke(_base_state(), config=config)

    assert result["revision_count"] == 1
    assert result["verdict"] == "approve"
    assert result["final_output"]
