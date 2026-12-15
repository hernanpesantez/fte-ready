# Copilot instructions for Titan Ready

Titan Ready is a learning app: agents guide an engineer from an app idea to a deployed Azure AI app, and every step is tagged with the Frontier Transformation Engineer (FTE) badge requirement it teaches. See README.md for the full design.

## Stack
- Backend: Python 3.12, FastAPI, `azure-ai-projects`, `azure-identity`. Code lives in `src/api/`.
- Frontend: React + TypeScript chat UI in `src/web/`, hosted on Azure Static Web Apps.
- Infrastructure: Terraform in `infra/`, deployed with `azd up`.

## Security rules (always)
- Never use API keys or connection strings. Authenticate with Microsoft Entra ID through `DefaultAzureCredential`, using the user-assigned managed identity (`AZURE_CLIENT_ID`).
- Never write secrets, keys, tokens, subscription IDs or tenant IDs into code, docs or commits.
- Use least-privilege roles (for example Foundry User, Search Index Data Reader), never Owner or Contributor for data access.
- Turn on Prompt Shields and content filters for any model or agent call that takes user input.

## Code style
- Small, focused modules with clear separation of concerns: one module per stage agent in `src/api/agents/`, one per tool in `src/api/tools/`.
- Type hints on all Python functions; Pydantic models for request and response bodies.
- Handle HTTP 429 with retry and exponential backoff, honoring `Retry-After`.
- Every new feature gets a test in `tests/`.

## How we work
- Each roadmap step follows Research, Plan, Implement, Review (RPI). Research and plan before writing code; review before committing.
- Tag code comments and docs with the exam objective a feature teaches when it is not obvious.
- Prefer official Microsoft Learn guidance over other sources, and link it.
