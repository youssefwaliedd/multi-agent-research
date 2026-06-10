"""Tavily web-search wrapper.

Keeps the Researcher agent decoupled from the Tavily SDK and enforces the
"3-5 results per sub-question" guardrail in one place.
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import TypedDict

from tavily import TavilyClient

from app.core.config import get_settings

logger = logging.getLogger("tools.search")


class SearchResult(TypedDict):
    title: str
    url: str
    content: str
    score: float


@lru_cache
def _client() -> TavilyClient:
    return TavilyClient(api_key=get_settings().tavily_api_key)


def search(query: str, max_results: int | None = None) -> list[SearchResult]:
    """Run a Tavily search and return normalized results.

    Capped at ``RESULTS_PER_SUBQUESTION`` (default 4). Network/SDK errors are
    swallowed and logged so a single failed sub-question never kills a run.
    """
    settings = get_settings()
    k = max_results or settings.results_per_subquestion
    k = max(1, min(k, 5))  # guardrail: 1..5

    try:
        response = _client().search(
            query=query,
            max_results=k,
            search_depth="basic",  # shorter snippets — keeps us under free-tier token limits
        )
    except Exception as exc:  # noqa: BLE001 - degrade gracefully
        logger.warning("tavily_search_failed", extra={"query": query, "error": str(exc)})
        return []

    results: list[SearchResult] = []
    for item in response.get("results", [])[:k]:
        # Cap each snippet so the Researcher's prompt stays small (free-tier TPM budget).
        content = (item.get("content") or "")[:600]
        results.append(
            SearchResult(
                title=item.get("title", "Untitled"),
                url=item.get("url", ""),
                content=content,
                score=float(item.get("score", 0.0)),
            )
        )
    return results
