"""Shared helpers for agent nodes: LLM invocation with defensive JSON parsing.

Includes rate-limit backoff so a full multi-agent run survives a free-tier
tokens-per-minute cap (common on Groq's free hosted API): on a rate-limit error
we wait out the window and retry rather than failing the run.
"""
from __future__ import annotations

import logging
import re
import time
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm import extract_json, get_llm

logger = logging.getLogger("agents")

_RETRY_AFTER_RE = re.compile(r"try again in ([0-9.]+)s", re.IGNORECASE)
_MAX_RATE_LIMIT_RETRIES = 4


def _is_rate_limit(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "rate_limit" in msg or "rate limit" in msg or "429" in msg or "tokens per minute" in msg


def _retry_delay(exc: Exception, attempt: int) -> float:
    """Honor the server's "try again in Xs" hint, else exponential backoff (cap 60s)."""
    m = _RETRY_AFTER_RE.search(str(exc))
    if m:
        return min(float(m.group(1)) + 1.0, 60.0)
    return min(8.0 * (2 ** attempt), 60.0)


def invoke_text(agent: str, system: str, user: str) -> str:
    """Invoke the agent's LLM and return raw text, retrying through rate limits."""
    llm = get_llm(agent)
    messages = [SystemMessage(content=system), HumanMessage(content=user)]

    for attempt in range(_MAX_RATE_LIMIT_RETRIES + 1):
        try:
            response = llm.invoke(messages)
            break
        except Exception as exc:  # noqa: BLE001
            if _is_rate_limit(exc) and attempt < _MAX_RATE_LIMIT_RETRIES:
                delay = _retry_delay(exc, attempt)
                logger.warning(
                    "rate_limited_backoff",
                    extra={"agent": agent, "attempt": attempt + 1, "sleep_s": delay},
                )
                time.sleep(delay)
                continue
            raise

    content = response.content
    if isinstance(content, list):  # some providers return content blocks
        content = "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )
    return content


def invoke_json(agent: str, system: str, user: str) -> Any:
    """Invoke the LLM expecting JSON; parse defensively, retrying once on failure.

    On a second failure, raises ValueError for the caller to degrade gracefully.
    """
    raw = invoke_text(agent, system, user)
    try:
        return extract_json(raw)
    except ValueError:
        # Retry once with an explicit nudge to emit valid JSON only.
        retry_user = (
            user
            + "\n\nYour previous response was not valid JSON. "
            "Respond with STRICT JSON only — no prose, no code fences."
        )
        raw = invoke_text(agent, system, retry_user)
        return extract_json(raw)
