"""Orchestrator: entry node. Builds the research plan and seeds loop state.

Routing after the Editor is handled by the conditional edge in build_graph.py;
this node's job on the first pass is to produce 3-5 sub-questions.
"""
from __future__ import annotations

from app.agents._helpers import invoke_json
from app.agents.prompts import ORCHESTRATOR_PLAN_PROMPT
from app.core.logging import timed_node
from app.graph.state import GraphState


@timed_node("orchestrator")
def orchestrator(state: GraphState) -> dict:
    # If a plan already exists (e.g. a later pass), don't regenerate it.
    if state.get("plan"):
        return {"log": ["Orchestrator: plan already set, routing existing work."]}

    goal = state["goal"]
    user = f"Research goal: {goal}\nOutput format: {state.get('output_format', 'report')}"

    try:
        data = invoke_json("orchestrator", ORCHESTRATOR_PLAN_PROMPT, user)
        plan = [str(q).strip() for q in data.get("plan", []) if str(q).strip()]
    except (ValueError, AttributeError):
        plan = []

    # Degrade gracefully: a single broad sub-question is better than crashing.
    if not plan:
        plan = [goal]

    plan = plan[:3]  # cap sub-questions to keep free-tier token usage in check
    return {
        "plan": plan,
        "revision_count": state.get("revision_count", 0),
        "max_revisions": state.get("max_revisions", 2),
        "log": [f"Orchestrator: drafted a {len(plan)}-question research plan."],
    }
