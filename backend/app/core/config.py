"""Application configuration loaded from environment / .env via pydantic-settings.

Everything secret (API keys) and tunable (model names, caps) lives here so the
rest of the codebase never reads os.environ directly.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ---- Secrets ----
    groq_api_key: str = ""
    tavily_api_key: str = ""

    # ---- Per-agent model assignment (Groq free hosted models) ----
    # Larger model for reasoning/writing roles, fast small model for high-volume roles.
    orchestrator_model: str = "llama-3.3-70b-versatile"
    writer_model: str = "llama-3.3-70b-versatile"
    editor_model: str = "llama-3.3-70b-versatile"
    researcher_model: str = "llama-3.1-8b-instant"
    summarizer_model: str = "llama-3.1-8b-instant"

    # ---- LLM tuning ----
    llm_temperature: float = 0.2
    # Completion budget counts against Groq's free-tier tokens-per-minute limit,
    # so keep it modest. This is the budget for the Writer (the actual deliverable);
    # the other agents reserve far less via max_tokens_for() below.
    llm_max_tokens: int = 2048

    # ---- Guardrails ----
    max_revisions: int = 1
    results_per_subquestion: int = 3

    # ---- Observability ----
    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_project: str = "multi-agent-research"

    # ---- Server ----
    cors_origins: str = "http://localhost:5173"
    log_level: str = "INFO"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def model_for(self, agent: str) -> str:
        """Resolve the configured model id for a given agent name."""
        return {
            "orchestrator": self.orchestrator_model,
            "writer": self.writer_model,
            "editor": self.editor_model,
            "researcher": self.researcher_model,
            "summarizer": self.summarizer_model,
        }.get(agent, self.orchestrator_model)

    def max_tokens_for(self, agent: str) -> int:
        """Per-agent completion budget.

        Groq's free tier counts the *reserved* max_tokens against the per-minute
        token limit, so only the Writer (which emits the deliverable) gets the full
        budget. The others emit small JSON/briefs and reserve far less — this is the
        single biggest lever for avoiding 429 rate-limit stalls on the free tier.
        """
        return {
            "orchestrator": 512,   # short JSON plan
            "researcher": 768,     # structured findings JSON
            "summarizer": 1024,    # the knowledge brief
            "writer": self.llm_max_tokens,  # the actual deliverable
            "editor": 512,         # verdict + critique JSON
        }.get(agent, self.llm_max_tokens)


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
