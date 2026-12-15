import asyncio
from typing import cast

import pytest
from azure.ai.projects.aio import AIProjectClient
from azure.core.exceptions import ClientAuthenticationError, ResourceNotFoundError

from api.services.exceptions import ModelUnavailableError
from api.services.readiness import ReadinessService


class FakeDeployments:
    def __init__(self, error: Exception | None = None, delay: float = 0) -> None:
        self.error = error
        self.delay = delay
        self.names: list[str] = []

    async def get(self, name: str) -> object:
        self.names.append(name)
        await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return {"name": name}


class FakeProject:
    def __init__(self, deployments: FakeDeployments) -> None:
        self.deployments = deployments


def make_service(deployments: FakeDeployments, timeout: float = 1.0) -> ReadinessService:
    project = cast(AIProjectClient, FakeProject(deployments))
    return ReadinessService(project, deployment="chat", timeout_seconds=timeout)


async def test_ready_when_deployment_exists() -> None:
    deployments = FakeDeployments()

    await make_service(deployments).check()

    assert deployments.names == ["chat"]


@pytest.mark.parametrize(
    "error",
    [ResourceNotFoundError("missing"), ClientAuthenticationError("not signed in")],
)
async def test_not_ready_on_azure_errors(error: Exception) -> None:
    with pytest.raises(ModelUnavailableError):
        await make_service(FakeDeployments(error=error)).check()


async def test_not_ready_on_timeout() -> None:
    with pytest.raises(ModelUnavailableError):
        await make_service(FakeDeployments(delay=1), timeout=0.01).check()
