# FTE Ready

An agentic app that walks an engineer from an app idea to a deployed Azure AI app, one stage at a time, and tags every step with the Frontier Transformation Engineer (FTE) badge requirement it teaches: the certifications, the Project Ready assessments and the Hypervelocity Engineering Framework.

> **Status:** in active development. The design is complete; the code is being built step by step (see [Build roadmap](#build-roadmap)). The [Quick start](#quick-start) works once roadmap step 11 is done.

## What is Titan

Titan is the badge type. The badge you earn is the Frontier Transformation Engineer (FTE) badge, the goal of a Microsoft-sponsored learning journey, hosted on LevelUp, for technical professionals who design, build and deploy AI-powered solutions. You earn the FTE badge by completing three milestones: certifications (GH-300, AI-103 and AB-100), Project Ready courses with assessments (80% to pass), and a Frontier CoE and Hypervelocity Engineering milestone.

For details, enrollment and instructions, see the official program page: https://skillupwithlevelup.com/frontier

## Who it is for

- **Engineers working toward the FTE badge:** clone the repo, deploy it to your own Azure subscription, and use it to plan and build your own AI app. You finish with a working app, you know why each piece is there, and every step counts toward the badge.
- **Contributors:** the app itself is built the same way it teaches, so the repo history is a worked example of every stage.

## FTE badge requirements

FTE Ready covers every item the FTE badge requires ([program page](https://skillupwithlevelup.com/frontier), December 15, 2026):

| Milestone | Requirement | Type |
|-----------|-------------|------|
| Certifications (3) | GH-300: GitHub Copilot, or GH-600: Agentic AI Developer | Required |
| | AI-103: Develop AI apps and agents on Azure | Required |
| | AB-100: Agentic AI Business Solutions Architect (needs an Associate cert first; AI-103 counts) | Required |
| Project Ready + Assessments (5, 80% each) | Activate organizational intelligence with Microsoft IQ | Required |
| | Build Frontier Firm productivity with Work IQ, Copilot and agents | Required |
| | Accelerate Agentic AI | Required |
| | Microsoft Fabric IQ and Data Agents | Required |
| | Implement Agent 365 to observe, govern and secure AI apps, Copilot and agents | Required |
| Frontier CoE and Hypervelocity Engineering | Hypervelocity Engineering Framework assessment (80%) | Required |
| | Create AI Center of Excellence; Industry Expertise for building AI agents | Optional |

### What each requirement covers, and where FTE Ready teaches it

Objectives come from public Microsoft Learn study guides and public LevelUp course pages (read December 15, 2026). The FTE assessments may test more than these pages show.

| Requirement | Main objectives (public) | Where FTE Ready teaches it |
|-------------|--------------------------|------------------------------|
| GH-300 GitHub Copilot | Responsible use; Copilot features (IDE, CLI, agent mode, MCP, code review, org policies); prompt engineering and context; productivity (code, tests, security); privacy and content exclusions | Every roadmap step is built with Copilot; step 1 sets it up, with a repo `.github/copilot-instructions.md` and content exclusions, explained in a "How this repo uses Copilot" page |
| GH-600 Agentic AI Developer | Agent architecture and SDLC (plan vs act, observability, autonomy); tools and MCP (allow lists, retries, rollback, escalation); memory and state; evaluation and tuning; multi-agent coordination; guardrails and human-in-the-loop | Stages 5 and 6, roadmap steps 3, 8, 9 (tools, multi-agent, human approval, evaluators). The stage tools are also exposed as an MCP server |
| AI-103 | Plan and manage; generative AI and agents; vision; text and speech; information extraction | All six stages; see [How it works](#how-it-works) |
| AB-100 | Plan (requirements, AI strategy, ROI/TCO, build/buy/extend, AI CoE); Design (Copilot Studio, Foundry, MCP, multi-agent); Deploy (monitoring, testing, ALM, RAI, security, governance) | Plan, Cost, Architecture, Security stages; Check stage for testing. The Plan stage includes a business case (ROI/TCO, build vs buy vs extend) |
| Activate organizational intelligence with Microsoft IQ (1 h) | Microsoft IQ layer: Work IQ, Fabric IQ, Foundry IQ, Web IQ, and Agent 365 as the control plane | Architecture stage explains which IQ fits which data. RAG step uses Foundry IQ (AI Search knowledge base) |
| Build Frontier Firm productivity with Work IQ, Copilot and agents (16 h, labs) | Microsoft 365 Copilot and Work IQ; licensing; extend Copilot with agents; Copilot Studio tools, integrations and governance; Agent 365 monitoring | No hands-on build, because it requires a Microsoft 365 tenant with Copilot. FTE Ready provides a short explainer and a quiz, then points the engineer to the LevelUp course and its labs for hands-on practice. |
| Accelerate Agentic AI (20 h, labs) | Foundry agents; tools, APIs and protocols (MCP); Foundry IQ and Fabric IQ; multi-agent with Microsoft Agent Framework; GitHub Copilot; Foundry Control Plane governance; Agent 365 observability; red teaming | Most of the roadmap (steps 3 to 9), including Microsoft Agent Framework for the multi-agent step and automated red teaming in Foundry in step 9 |
| Microsoft Fabric IQ and Data Agents (8 h, labs) | Ontologies; create, configure and evaluate Fabric data agents; mirrored databases; connect to Foundry, Copilot Studio, MCP, Power BI; lifecycle (CI/CD, permissions) | No hands-on build, because it requires Fabric capacity. FTE Ready provides a short explainer and a quiz, then points the engineer to the LevelUp course and its labs for hands-on practice. |
| Implement Agent 365 to observe, govern and secure AI apps, Copilot and agents (12 h) | Agent 365 as control plane; observe (registry, usage); govern (policies, owners, blocking); secure (Entra Agent ID, Purview, Defender) | No hands-on build, because it requires an Agent 365 license. FTE Ready provides a short explainer and a quiz, then points the engineer to the LevelUp course and its labs for hands-on practice. |
| Hypervelocity Engineering Framework (required, 1.5 h) | Course objectives not published on the public LevelUp page. Microsoft's public HVE Core project describes AI-assisted engineering with GitHub Copilot using Research, Plan, Implement, Review (RPI) | FTE Ready itself is built with the RPI loop, one cycle per roadmap step. To be confirmed against the course content |
| Create AI Center of Excellence (optional, 2 h) | Public LevelUp page shows only generic text. Microsoft's Cloud Adoption Framework: AI strategy, skills, pilots, standards, intake and reusable assets | Plan stage links the app to CoE practices (reusable templates in `infra/`, responsible AI checklist) |
| Industry Expertise for building AI agents (optional, 1 h) | No public objectives published | The Plan stage asks for the engineer's industry and suggests agent use cases for it. To be confirmed against the course content |

## How it works

The engineer types an idea, for example "a chatbot over our HR policies". Agents guide them through six stages. Each stage ends with a short exam-style quiz.

| # | Stage | What the agent does | FTE items it covers |
|---|-------|---------------------|-----------------------|
| 1 | Plan | Picks models, deployment type (Standard / Provisioned / Batch; Global / Data Zone / Regional) and region, with reasons. Builds the business case (ROI/TCO, build vs buy vs extend) and suggests agent use cases for the engineer's industry | AI-103: Plan and manage (25-30%). AB-100: Plan. Industry Expertise (optional). Create AI CoE (optional) |
| 2 | Cost | Estimates cost from the Azure Retail Prices API; explains quotas (TPM/RPM) and rate limits | AI-103: Plan and manage (25-30%). AB-100: Plan (TCO) |
| 3 | Architecture | Generates a diagram; critiques an uploaded diagram with vision; explains which IQ (Work, Fabric, Foundry, Web) fits which data | AI-103: Computer vision (10-15%). AB-100: Design. Microsoft IQ |
| 4 | Security and Responsible AI | User-assigned managed identity, keyless auth, Foundry roles, Prompt Shields, groundedness, content filters, red teaming | AI-103: Plan and manage (25-30%). AB-100: Deploy (RAI, security, governance). GH-600: guardrails. Accelerate Agentic AI: governance, red teaming |
| 5 | Build | Generates starter code + Terraform the engineer deploys into their own subscription; tools, MCP, multi-agent, human approval | AI-103: Generative AI and agents (30-35%). GH-600: tools, MCP, multi-agent, human-in-the-loop. Accelerate Agentic AI. GH-300 and Hypervelocity: built with Copilot using the RPI loop |
| 6 | Check | Exam-style quiz per stage; tracks weak spots. Short explainers + quizzes for Work IQ/Copilot, Fabric IQ and Agent 365, with links to the LevelUp courses and labs | AI-103: evaluation. AB-100: Deploy (testing). GH-600: evaluation. Work IQ/Copilot, Fabric IQ and Agent 365 assessments (concepts only) |

Cross-cutting features:

| Feature | FTE items it covers |
|---------|-----------------------|
| RAG over Microsoft Learn docs (Foundry IQ: hybrid search + semantic ranker) | AI-103: Information extraction (10-15%). Microsoft IQ. Accelerate Agentic AI: Foundry IQ |
| Ingest PDFs and images (Content Understanding / OCR skillset) | AI-103: Information extraction (10-15%) |
| Summaries, entities, sentiment, translation | AI-103: Text analysis (10-15%) |
| Voice input/output, speech translation | AI-103: Text analysis and speech (10-15%) |
| Tracing, evaluation, token analytics | AI-103: Generative AI and agents (30-35%). AB-100: Deploy (monitoring). GH-600: observability. Accelerate Agentic AI: observability |
| Repo built with GitHub Copilot (`.github/copilot-instructions.md`, content exclusions) | GH-300 |
| Every roadmap step done as Research, Plan, Implement, Review | Hypervelocity Engineering Framework |

## Architecture

| Azure service | Role in FTE Ready |
|---------------|---------------------|
| Microsoft Foundry resource + project | Hosts model deployments, agents, evaluations, connections |
| Foundry Agent Service | Runs the stage agents (tools, function calling, memory, multi-agent) |
| Azure AI Search | Index of Microsoft Learn content; hybrid + vector + semantic ranker |
| Azure Content Understanding (Foundry Tools) | Extracts content from uploaded PDFs, images, diagrams |
| Azure Speech / Translator (Foundry Tools) | Voice tutor and translation |
| Foundry guardrails (Azure AI Content Safety) | Prompt Shields, content filters, groundedness |
| Application Insights | Tracing of agent steps, tool calls, tokens |
| Azure Static Web Apps (Free plan) | Hosts the React + TypeScript frontend (static files on a global edge network) |
| Azure App Service | Hosts the FastAPI backend, with the user-assigned managed identity |
| Azure Retail Prices API | Public, unauthenticated price lookup (`https://prices.azure.com/api/retail/prices`) |

Backend: Python, FastAPI, `azure-ai-projects` SDK, `azure-identity`.
Frontend: **React + TypeScript** web app with a chat UI, hosted on **Azure Static Web Apps**. It calls the **Python FastAPI** backend on App Service directly at its URL, with CORS on App Service allowing only the Static Web Apps origin.

Why not link the backend through Static Web Apps ("bring your own API")? Linking needs the Standard plan, caps each API request at 45 seconds and does not support WebSockets. Agent runs can be long and the voice tutor streams audio, so the frontend calls App Service directly.

### Auth rules (keyless)

- No API keys. Key auth is turned off on the Foundry and AI Search resources. The app signs in with Microsoft Entra ID tokens.
- **Identity in Azure: a user-assigned managed identity** (`id-fte-ready`), created by Terraform before the app exists. Roles are assigned to it once and it can be shared by every compute resource the app adds later (App Service, a job, a function). It survives if the app is deleted and recreated.
- **System-assigned managed identity** is not used: it belongs to one resource and is deleted with it. The comparison below is also covered in the quizzes:

| | System-assigned | User-assigned (used here) |
|---|---|---|
| Lifecycle | Created and deleted with one resource | Its own Azure resource; lives until you delete it |
| Sharing | One resource only | Many resources can use it |
| Roles assigned | After the resource exists | Before any app exists |
| Code setting | None | Set `AZURE_CLIENT_ID` to the identity's client ID |

- Credential in code: `DefaultAzureCredential` (uses the user-assigned identity in Azure through `AZURE_CLIENT_ID`, and your `az login` locally). For production hardening, `ManagedIdentityCredential(client_id=...)` skips the other credential types.
- Foundry token scope: `https://ai.azure.com/.default`.
- Roles (least privilege), assigned to the user-assigned identity unless noted:
  - **Foundry User** on the Foundry project: call models and run agents.
  - **Search Index Data Reader** on the AI Search service: query the index.
  - End users who only chat with an existing agent: **Foundry Agent Consumer**.
  - Owner/Contributor are control plane only; they do not grant data access.

## Repository layout

```
fte-ready/
├── README.md
├── LICENSE                 # Apache 2.0
├── .gitignore              # Python, Node.js, Terraform and azd state
├── .devcontainer/          # devcontainer.json: Python, Node.js, az, azd, Terraform, gh
├── azure.yaml              # azd config; infra.provider: terraform
├── infra/                  # Terraform (.tf) files for all Azure resources
├── pyproject.toml          # backend dependencies (pinned) and ruff, mypy, pytest settings
├── .env.example            # local settings template (no secrets)
├── src/
│   ├── api/                # FastAPI backend (Python package `api`)
│   │   ├── main.py         # app factory, lifespan (shared Foundry clients), request logging
│   │   ├── config.py       # settings from environment variables
│   │   ├── routers/        # HTTP routes: /health, /health/ready, /chat, /plan-coach/turns
│   │   ├── services/       # Foundry clients, chat, readiness; error types
│   │   ├── agents/         # one module per stage agent, plus the agent CLI (create versions)
│   │   └── tools/          # function-calling tools (pricing, diagram, quiz)
│   └── web/                # frontend: React + TypeScript, chat UI
├── docs/                   # how-to pages, including how this repo uses Copilot
├── data/                   # sample docs to index
├── tests/                  # pytest; Foundry calls are mocked, no Azure needed
└── .github/
    ├── copilot-instructions.md
    └── workflows/          # CI (lint, type check, tests) and CD
```

## Prerequisites

Works the same on Windows, macOS, Linux or WSL. Every command in this README runs in a Linux terminal inside the dev container, whatever your machine runs.

- Your own Azure subscription where you can create resources and assign roles (Owner, or Contributor + User Access Administrator). Each engineer deploys into their own subscription.
- A GitHub account.

Then pick one way to get the tools:

| Path | What you install on your machine | Notes |
|------|----------------------------------|-------|
| **A. GitHub Codespaces (recommended)** | Nothing. A browser is enough | Codespaces runs the dev container in the cloud. Uses your GitHub Codespaces hours |
| **B. Dev container on your machine** | [Docker Desktop](https://docs.docker.com/get-started/get-docker/) (or another Docker engine) + [VS Code](https://code.visualstudio.com/) + [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers) | Same container, runs locally |
| C. No container | The tools below, from each official install page | Only if you can't run A or B |

The dev container (`.devcontainer/devcontainer.json`) installs these tools for you:

| Tool | Dev container feature | Official install page (path C) |
|------|----------------------|--------------------------------|
| Python 3.12 | `ghcr.io/devcontainers/features/python:1` | https://www.python.org/downloads/ |
| Azure CLI (`az`) | `ghcr.io/devcontainers/features/azure-cli:1` | https://learn.microsoft.com/cli/azure/install-azure-cli |
| Azure Developer CLI (`azd`) | `ghcr.io/azure/azure-dev/azd:latest` | https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd |
| Terraform | `ghcr.io/devcontainers/features/terraform:1` | https://developer.hashicorp.com/terraform/install |
| GitHub CLI (`gh`) | `ghcr.io/devcontainers/features/github-cli:1` | https://cli.github.com/ |
| Node.js LTS + npm (frontend) | `ghcr.io/devcontainers/features/node:1` | https://nodejs.org/en/download |
| Git | included in the base image | https://git-scm.com/downloads |

## Quick start

1. Open the repo (https://github.com/hernanpesantez/fte-ready) in the dev container:
   - Path A: on GitHub, select **Code > Codespaces > Create codespace**.
   - Path B: clone the repo, open the folder in VS Code, run **Dev Containers: Reopen in Container**.
2. In the container terminal, sign in and deploy:

```bash
az login --use-device-code          # works in Codespaces and locally
azd config set auth.useAzCliAuth true

azd up                              # asks for an environment name, your subscription and a region,
                                    # then provisions with Terraform and deploys the app
```

`azd up` asks for the subscription and region the first time and saves them in `.azure/<env>/.env` (`AZURE_SUBSCRIPTION_ID`, `AZURE_LOCATION`). To skip the prompts, run `azd up --subscription <SUBSCRIPTION_ID> --location <region>`. Pick a region from [Supported regions](#supported-regions).

3. Run the app locally after provisioning. Backend, in one terminal:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env                # then set FOUNDRY_PROJECT_ENDPOINT (terraform output foundry_project_endpoint)
uvicorn api.main:create_app --factory --reload
```

   Check it at http://localhost:8000/health (process up), http://localhost:8000/health/ready (model deployment reachable) and http://localhost:8000/docs (try `/chat`).

   To try the Plan coach, create its agent version first: `python -m api.agents.cli create-version`. See [docs/plan-coach.md](docs/plan-coach.md).

   Run the same checks as CI before you push:

```bash
ruff check . && ruff format --check . && mypy && pytest
```

   Frontend (chat UI), in a second terminal:

```bash
cd src/web
npm install
npm run dev
```

4. Tear down everything: `azd down`.

## Supported regions

Use one of these regions. Each one has every service the app needs, checked on Microsoft Learn on December 15, 2026:

**Australia East, Canada Central, East US, East US 2, Japan East, Southeast Asia, Sweden Central, UK South, West Europe, West US 3.**

East US or Sweden Central is a good default. Learn marks East US 2 and West Europe as high-demand for new Azure AI Search services, so creating one there can fail.

| Service | What limits the list |
|---------|----------------------|
| Foundry Agent Service | Agents in 30 regions, but function tools are missing in South Central US, West US, North Central US and Brazil South |
| Content Understanding | Only 14 regions; this is the tightest limit |
| Azure AI Search with semantic ranker | Available in every region above |
| Speech, incl. Voice Live | Available in every region above |
| Translator | Available in every region above (the text API also has a global endpoint) |
| Models (Global Standard) | Global Standard has the widest region coverage, but each model differs. Check your chosen model on the model region page before `azd up` |
| App Service, Application Insights, Static Web Apps | Not checked region by region. Static Web Apps serves files globally, but its resource is created in a limited set of regions. If `azd up` reports one as unavailable, pick another region from the list |

## Build roadmap

Each step follows the Research, Plan, Implement, Review loop (Hypervelocity), is documented as it is built, and ends with an exam-style question tagged to its FTE item.

1. **Setup:** repo, dev container, `.github/copilot-instructions.md` and a "How this repo uses Copilot" page (GH-300). Terraform in `infra/` from the start: resource group, Foundry resource + project, one model deployment (choose deployment type and region). Every later step adds its resources to the same Terraform.
2. **Keyless auth:** user-assigned managed identity (and why not system-assigned), key auth off, role assignments, `DefaultAzureCredential`, connect FastAPI to the Foundry project.
3. **First agent:** Plan stage agent with instructions and one tool (function calling). Adds the business case (ROI/TCO, build vs buy vs extend; AB-100) and industry use cases. First part done: the Plan coach prompt agent returns a one-page plan as JSON, with explicit agent versions ([docs/plan-coach.md](docs/plan-coach.md)).
4. **Cost agent:** Retail Prices API tool, quota and rate-limit handling (retry with backoff on 429).
5. **RAG:** AI Search index of Learn content; chunking with overlap, vectorization, hybrid search, semantic ranker; connect index to the agent.
6. **Vision:** generate architecture diagrams; critique uploaded diagrams; extract content with Content Understanding.
7. **Speech and text:** voice tutor (speech-to-text, text-to-speech), translation, summaries and sentiment.
8. **Multi-agent:** orchestrate the six stages with Microsoft Agent Framework; expose stage tools as an MCP server; human approval before generating deployable code.
9. **Safety and quality:** Prompt Shields, content filters, groundedness checks, evaluators, automated red teaming in Foundry, tracing in Application Insights.
10. **Quiz agent:** per-stage exam-style questions; track weak spots. Adds short explainers + quizzes for Work IQ/Copilot, Fabric IQ and Agent 365, with links to the LevelUp courses and labs.
11. **Deployment and CI/CD:** wire `infra/` into `azd up` (`azure.yaml`), GitHub Actions (`azd pipeline config`), Terraform remote state.
12. **Generated apps:** Build stage outputs starter code + Terraform with each resource explained. Bicep option later.

## Tech stack

| Layer | Choice |
|-------|--------|
| Frontend | React + TypeScript chat UI on Azure Static Web Apps |
| Backend | Python FastAPI on Azure App Service |
| AI platform | Microsoft Foundry (models, Agent Service, guardrails), Azure AI Search, Foundry Tools |
| Identity | User-assigned managed identity, keyless (Microsoft Entra ID) |
| Infrastructure | Terraform, deployed with the Azure Developer CLI (`azd up`) |
| Subscription and region | Your own; `azd up` asks for both. See [Supported regions](#supported-regions) |

## Notes

- Foundry role names were renamed recently (for example, Foundry User was Azure AI User). Check current names on Microsoft Learn before assigning.
- Groundedness detection in Azure AI Content Safety retires April 30, 2027; Microsoft points to Foundry evaluation tooling instead.
- AI-103 does not test Terraform. It is included so anyone can deploy the app into their own subscription with one command.

## Disclaimer

FTE Ready is an independent community project. It is not affiliated with, endorsed by or supported by Microsoft. Product, certification and program names belong to their owners. Exam objectives change, so always check the official study guides.

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE).

## Sources

- Frontier Transformation Engineer (FTE) program page: https://skillupwithlevelup.com/frontier
- GH-300 study guide: https://learn.microsoft.com/credentials/certifications/resources/study-guides/gh-300
- GH-600 study guide: https://learn.microsoft.com/credentials/certifications/resources/study-guides/gh-600
- AB-100 study guide: https://learn.microsoft.com/credentials/certifications/resources/study-guides/ab-100
- Activate organizational intelligence with Microsoft IQ: https://catalog.skillupwithlevelup.com/course/TF-E2C8D711
- Build Frontier Firm productivity with Work IQ, Copilot and agents: https://catalog.skillupwithlevelup.com/course/TF-F189CA41
- Accelerate Agentic AI: https://catalog.skillupwithlevelup.com/course/TF-938A414A
- Microsoft Fabric IQ and Data Agents: https://catalog.skillupwithlevelup.com/course/TF-5EAB3D87
- Implement Agent 365: https://skillupwithlevelup.com/course-detail/2421503
- Hypervelocity Engineering Framework (LevelUp page): https://skillupwithlevelup.com/course-detail/2421513
- HVE Core (public Microsoft project): https://microsoft.github.io/hve-core/docs/getting-started
- Create AI Center of Excellence (LevelUp page): https://skillupwithlevelup.com/course-detail/2421512
- Establish an AI Center of Excellence (CAF): https://learn.microsoft.com/azure/cloud-adoption-framework/ai/center-of-excellence
- azd dev container feature: https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd
- Dev container features list: https://containers.dev/features
- Microsoft IQ module (Learn): https://learn.microsoft.com/training/modules/connect-agents-microsoft-iq-github-copilot/
- Fabric data agents module (Learn): https://learn.microsoft.com/training/modules/implement-fabric-data-agents/
- Agent 365 learning path (Learn): https://learn.microsoft.com/training/paths/agent-365-solutions/
- `azd up` prompts (environment, subscription, location): https://learn.microsoft.com/azure/developer/azure-developer-cli/custom-prompts
- Foundry Agent Service regions and tool support: https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions
- Content Understanding regions: https://learn.microsoft.com/azure/ai-services/content-understanding/language-region-support
- Azure AI Search regions (semantic ranker): https://learn.microsoft.com/azure/search/search-region-support
- Speech regions, incl. Voice Live: https://learn.microsoft.com/azure/ai-services/speech-service/regions
- Translator region support: https://learn.microsoft.com/azure/ai-services/translator/region-support
- Static Web Apps API constraints (Standard plan, 45-second limit, no WebSockets): https://learn.microsoft.com/azure/static-web-apps/apis-overview
- Model region availability (Global Standard): https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability
