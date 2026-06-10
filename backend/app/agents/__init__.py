"""Agent nodes for the research graph.

Each agent is a ``node(state) -> dict`` returning only the keys it updates.

Note: we deliberately do NOT re-export the node functions here. Each node lives
in a submodule whose name matches the function (e.g. ``orchestrator``); importing
the function onto the package would shadow the submodule and make its internals
(``invoke_json``, ``search``) unreachable for mocking. Import from the submodule:

    from app.agents.orchestrator import orchestrator
"""
