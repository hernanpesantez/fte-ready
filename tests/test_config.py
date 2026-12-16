import pytest
from pydantic import ValidationError

from api.config import Settings


def test_defaults() -> None:
    settings = Settings(
        foundry_project_endpoint="https://x.services.ai.azure.com/api/projects/p/",
        _env_file=None,
    )

    assert settings.foundry_project_endpoint == "https://x.services.ai.azure.com/api/projects/p"
    assert settings.foundry_model_deployment_name == "chat"
    assert settings.max_retries == 3
    assert settings.plan_coach_format_retries == 1


def test_reads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FOUNDRY_PROJECT_ENDPOINT", "https://x.services.ai.azure.com/api/projects/p")
    monkeypatch.setenv("FOUNDRY_MODEL_DEPLOYMENT_NAME", "other")

    settings = Settings(_env_file=None)

    assert settings.foundry_model_deployment_name == "other"


def test_endpoint_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FOUNDRY_PROJECT_ENDPOINT", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_endpoint_must_be_https() -> None:
    with pytest.raises(ValidationError):
        Settings(foundry_project_endpoint="http://insecure", _env_file=None)
