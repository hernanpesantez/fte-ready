from fastapi.testclient import TestClient

from api.services.exceptions import ModelUnavailableError
from tests.conftest import FakeReadinessService


def test_liveness_is_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_when_deployment_is_reachable(client: TestClient) -> None:
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "deployment": "chat"}


def test_not_ready_when_deployment_is_unreachable(
    client: TestClient, readiness_service: FakeReadinessService
) -> None:
    readiness_service.error = ModelUnavailableError()

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "model_unavailable"
