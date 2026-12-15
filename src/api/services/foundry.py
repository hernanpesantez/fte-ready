"""Create and close the Foundry clients once per app lifetime.

AI-103 (plan and manage, security): keyless access. DefaultAzureCredential uses your
`az login` locally and the user-assigned managed identity in Azure (AZURE_CLIENT_ID).
The identity needs the Foundry User role on the Foundry resource. No API keys anywhere.
"""

from dataclasses import dataclass

from azure.ai.projects.aio import AIProjectClient
from azure.identity.aio import DefaultAzureCredential
from openai import AsyncOpenAI

from api.config import Settings


@dataclass
class FoundryClients:
    credential: DefaultAzureCredential
    project: AIProjectClient
    openai: AsyncOpenAI

    async def aclose(self) -> None:
        await self.openai.close()
        await self.project.close()
        await self.credential.close()


def create_foundry_clients(settings: Settings) -> FoundryClients:
    credential = DefaultAzureCredential()
    project = AIProjectClient(endpoint=settings.foundry_project_endpoint, credential=credential)
    # The OpenAI client retries 408/409/429/5xx and timeouts with exponential backoff and
    # honors the Retry-After header, so we configure it instead of writing our own loop.
    openai = project.get_openai_client(
        max_retries=settings.max_retries,
        timeout=settings.request_timeout_seconds,
    )
    return FoundryClients(credential=credential, project=project, openai=openai)
