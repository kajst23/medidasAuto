"""Application configuration, loaded from environment variables / .env.

No secrets ever live in code. Every value that could change between
deployments (provider, model name, batching limits, feature flags) is
configurable here instead of being hardcoded elsewhere.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

LLMProviderName = Literal["gemini", "anthropic", "mock"]


class Settings(BaseSettings):
    """Runtime configuration for MedidasAuto.

    Values are read from environment variables (and a local ``.env`` file,
    if present) via pydantic-settings. See ``.env.example`` for the full
    list of supported variables and their meaning.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- LLM provider ---
    llm_provider: LLMProviderName = Field(default="mock")
    llm_model: str = Field(default="")
    gemini_api_key: str = Field(default="")
    anthropic_api_key: str = Field(default="")

    # --- Batching / resilience ---
    batch_max_messages: int = Field(default=15, ge=1, le=200)
    batch_max_tokens: int = Field(default=6000, ge=500)
    llm_max_retries: int = Field(default=4, ge=0, le=10)

    # --- Privacy ---
    pii_masking_enabled: bool = Field(default=True)

    # --- Storage ---
    database_path: str = Field(default="data/history.db")

    # --- UX ---
    estimated_seconds_saved_per_message: int = Field(default=45, ge=0)

    @property
    def database_file(self) -> Path:
        """Absolute path to the SQLite database file, creating its parent dir."""
        path = Path(self.database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def has_api_key_for_current_provider(self) -> bool:
        """Whether an API key is configured for the currently selected provider."""
        if self.llm_provider == "gemini":
            return bool(self.gemini_api_key)
        if self.llm_provider == "anthropic":
            return bool(self.anthropic_api_key)
        return True  # mock provider needs no key


def get_settings() -> Settings:
    """Build a fresh Settings instance from the current environment.

    Not cached at module level so tests can freely monkeypatch environment
    variables between calls. UI code caches this itself via
    ``st.cache_resource`` where appropriate.
    """
    return Settings()
