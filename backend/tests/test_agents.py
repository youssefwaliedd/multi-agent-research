"""Unit tests: each agent against fixed fake inputs with the LLM/search mocked.

Note: agent functions share their module name with the function (e.g. the
``orchestrator`` function lives in ``app.agents.orchestrator``), and the package
``__init__`` re-exports the function, shadowing the submodule attribute. So we
call the functions via ``app.agents`` and patch internals with string targets,
which pytest resolves against the real module.
"""
from __future__ import annotations

from app.agents.editor import editor
from app.agents.orchestrator import orchestrator
from app.agents.researcher import researcher
from app.agents.summarizer import summarizer
from app.agents.writer import writer


def test_orchestrator_builds_plan(monkeypatch):
    monkeypatch.setattr(
        "app.agents.orchestrator.invoke_json", lambda *a, **k: {"plan": ["q1", "q2", "q3"]}
    )
    out = orchestrator({"goal": "Compare vector DBs", "output_format": "comparison"})
    assert out["plan"] == ["q1", "q2", "q3"]
    assert out["max_revisions"] == 2
    assert out["revision_count"] == 0
    assert out["log"]


def test_orchestrator_degrades_on_bad_json(monkeypatch):
    def boom(*a, **k):
        raise ValueError("no json")

    monkeypatch.setattr("app.agents.orchestrator.invoke_json", boom)
    out = orchestrator({"goal": "My goal"})
    assert out["plan"] == ["My goal"]  # graceful fallback


def test_researcher_returns_structured_findings(monkeypatch):
    monkeypatch.setattr(
        "app.agents.researcher.search",
        lambda q, **k: [{"title": "T", "url": "https://x", "content": "c", "score": 1.0}],
    )
    monkeypatch.setattr(
        "app.agents.researcher.invoke_json",
        lambda *a, **k: {
            "findings": [
                {
                    "claim": "Claim A",
                    "detail": "Detail A",
                    "source_url": "https://x",
                    "source_title": "T",
                }
            ]
        },
    )
    out = researcher({"plan": ["q1"], "findings": []})
    assert len(out["findings"]) == 1
    f = out["findings"][0]
    assert f["claim"] == "Claim A"
    assert f["_question"] == "q1"  # tracked for needs_more_research dedupe


def test_researcher_skips_already_covered(monkeypatch):
    monkeypatch.setattr("app.agents.researcher.search", lambda q, **k: [])
    existing = [
        {"claim": "c", "detail": "d", "source_url": "u", "source_title": "t", "_question": "q1"}
    ]
    out = researcher({"plan": ["q1"], "findings": existing})
    assert out["findings"] == existing  # no re-research of q1


def test_summarizer_writes_brief(monkeypatch):
    monkeypatch.setattr("app.agents.summarizer.invoke_text", lambda *a, **k: "## Brief\nstuff")
    out = summarizer(
        {
            "goal": "g",
            "plan": ["q1"],
            "findings": [
                {"claim": "c", "detail": "d", "source_url": "u", "source_title": "t", "_question": "q1"}
            ],
        }
    )
    assert "Brief" in out["brief"]


def test_summarizer_handles_no_findings():
    out = summarizer({"goal": "g", "plan": ["q1"], "findings": []})
    assert "Gaps and weak evidence" in out["brief"]


def test_writer_produces_draft(monkeypatch):
    captured = {}

    def fake(agent, system, user):
        captured["user"] = user
        return "# Report\nbody [1]\n## Sources\n[1] T - https://x"

    monkeypatch.setattr("app.agents.writer.invoke_text", fake)
    out = writer({"goal": "g", "output_format": "report", "audience": "execs", "brief": "B"})
    assert "Report" in out["draft"]
    assert "execs" in captured["user"]


def test_writer_incorporates_critique(monkeypatch):
    captured = {}

    def fake(agent, system, user):
        captured["user"] = user
        return "revised"

    monkeypatch.setattr("app.agents.writer.invoke_text", fake)
    out = writer({"goal": "g", "brief": "B", "critique": "fix the intro"})
    assert "fix the intro" in captured["user"]
    assert "revised" in out["draft"]


def test_editor_returns_verdict(monkeypatch):
    monkeypatch.setattr(
        "app.agents.editor.invoke_json",
        lambda *a, **k: {"verdict": "revise_writing", "critique": "tighten tone"},
    )
    out = editor({"draft": "d", "brief": "b"})
    assert out["verdict"] == "revise_writing"
    assert out["critique"] == "tighten tone"


def test_editor_degrades_to_approve_on_bad_output(monkeypatch):
    monkeypatch.setattr("app.agents.editor.invoke_json", lambda *a, **k: {"verdict": "garbage"})
    out = editor({"draft": "d", "brief": "b"})
    assert out["verdict"] == "approve"  # safe default, never loops forever
