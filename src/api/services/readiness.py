"""Readiness: can we reach the Foundry project and does the model deployment exist?

Reads the deployment's metadata instead of calling the model, so probes cost no tokens.
"""

import asyncio
import logging

from azure.ai.projects.aio import AIProjectClient
from azure.core.exceptions import AzureError, ResourceNotFoundError

from api.services.exceptions import ModelUnavailableError

logger = logging.getLogger(__name__)


class ReadinessService:
    def __init__(self, project: AIProjectClient, deployment: str, timeout_seconds: float) -> None:
        self._project = project
        self._deployment = deployment
        self._timeout_seconds = timeout_seconds

    @property
    def deployment(self) -> str:
        return self._deployment

    async def check(self) -> None:
        try:
            async with asyncio.timeout(self._timeout_seconds):
                await self._project.deployments.get(self._deployment)
        except ResourceNotFoundError as exc:
            logger.error("Model deployment not found", extra={"deployment": self._deployment})
            raise ModelUnavailableError from exc
        except TimeoutError as exc:
            logger.warning("Readiness check timed out")
            raise ModelUnavailableError from exc
        except AzureError as exc:  # includes credential and permission failures
            logger.error("Readiness check failed", extra={"error": type(exc).__name__})
            raise ModelUnavailableError from exc
