"""Application settings, read once from environment variables (or a local .env file)."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Everything the API needs to start. No keys or secrets: auth is Microsoft Entra ID."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Format: https://<resource>.services.ai.azure.com/api/projects/<project>
    foundry_project_endpoint: str
    foundry_model_deployment_name: str = "chat"

    # AI-103 (plan and manage): quota is counted in tokens per minute, and the service
    # estimates each request as prompt tokens + max output tokens. A cap keeps both cost
    # and TPM usage predictable.
    max_output_tokens: int = Field(default=1024, ge=16, le=32_768)

    # Reliability: how long one model call may take, and how many times the OpenAI client
    # retries 429/5xx/timeouts (exponential backoff, honoring Retry-After).
    request_timeout_seconds: float = Field(default=30.0, gt=0)
    max_retries: int = Field(default=3, ge=0, le=10)
    readiness_timeout_seconds: float = Field(default=5.0, gt=0)

    # Plan coach (stage 1). The agent lives in Foundry under this name. Leave the version
    # empty to always call the latest version, or pin one (e.g. "2") to keep a known one.
    plan_coach_agent_name: str = Field(
        default="plan-coach", pattern=r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$"
    )
    plan_coach_agent_version: str | None = Field(default=None, pattern=r"^[0-9]+$")
    # When a reply breaks the output format, ask the coach again this many times, with a
    # note naming the broken rules. Each retry is one more model call (tokens and time)
    # and adds the note and the new answer to the conversation. 0 turns retries off.
    plan_coach_format_retries: int = Field(default=1, ge=0, le=2)

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("plan_coach_agent_version", mode="before")
    @classmethod
    def _empty_means_latest(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("foundry_project_endpoint")
    @classmethod
    def _must_be_https(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        if not value.startswith("https://"):
            raise ValueError("must be an https:// Foundry project endpoint")
        return value


@lru_cache
def get_settings() -> Settings:
    # Missing FOUNDRY_PROJECT_ENDPOINT fails here, at startup, with a clear message.
    return Settings()  # values come from the environment
