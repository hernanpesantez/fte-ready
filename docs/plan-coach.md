# Plan coach (stage 1)

The Plan coach is the first FTE Ready agent. An engineer describes an app idea; the coach asks a few short questions, one at a time, then returns a one-page plan as JSON. Later stages (Cost, Architecture) read that JSON.

AI-103: Generative AI and agentic solutions (30-35%), Plan and manage an Azure AI solution (25-30%).

## What it returns

Every answer is one JSON object, a "turn":

| Field | When | What |
|-------|------|------|
| `kind` | always | `question` or `plan` |
| `question` | `kind` is `question` | The next interview question |
| `plan` | `kind` is `plan` | The one-page plan |

The plan has:

- `problem` and `users`
- `features`: 3 to 5 user stories, each with a `done_when` check
- `constraints`: `data`, `users`, `region`, `budget` ("Not decided yet" when unknown)
- `azure_services`: each with `why`
- `fte_skills`: FTE badge items the plan practices, picked only from the list in `src/api/agents/fte_skills.py`, each with `why`
- `open_questions`

See the full JSON schema with `python -m api.agents.cli show-schema`.

## How it works

| Piece | File | Notes |
|-------|------|-------|
| Agent definition | `src/api/agents/plan_coach.py` | A **prompt agent**: model deployment + instructions + output format, stored in Foundry Agent Service under the name `plan-coach` |
| Output schema | same file | Pydantic models. The strict JSON schema sent to Foundry is built from them, and every reply is validated with them |
| FTE items | `src/api/agents/fte_skills.py` | The list the coach must pick from. It becomes an `enum` in the schema |
| Versions | `src/api/agents/cli.py` | You create versions on purpose. The API never does |
| Conversation | `src/api/services/plan_coach.py` | History is kept in Foundry as a **conversation**; the API keeps only its id |
| HTTP | `POST /plan-coach/turns` | One message in, one turn out |

### Agent versions

In Foundry Agent Service an agent is a named definition with **versions**. A version can't be changed: a new model, new instructions or a new schema means a new version. Calls name the agent with an `agent_reference`; with no version they get the latest, with a version they get exactly that one.

That is why creating a version is a command you run, not something the API does at startup: restarting the API never changes the agent behind it, and you always know which version you are testing. To keep a known version while you try a new one, set `PLAN_COACH_AGENT_VERSION` in `.env`.

### Structured output, then validation

The definition asks for structured output with a strict JSON schema, so the model is constrained to the shape. Strict mode has rules: every property is required (optional ones are a union with `null`), `additionalProperties` is `false`, and keywords such as `minItems` or `maxLength` are not supported. So "3 to 5 features" is checked by Pydantic when the reply comes back, not by the schema. A reply that doesn't match returns `502 invalid_agent_output`.

One open point: the Foundry REST reference lists `text.format` with `json_schema` on a prompt agent definition, but the Azure OpenAI structured outputs page still says structured outputs aren't supported with Foundry Agent Service. Your first `create-version` settles it. If Foundry rejects the `text` setting, the agent still works from its instructions alone, and the Pydantic validation keeps bad replies out.

### Permissions

The Foundry User role (already assigned in `infra/identity.tf`) covers creating agents and interacting with them. No new role is needed.

## Run it

1. Set `FOUNDRY_PROJECT_ENDPOINT` in `.env` and sign in with `az login`.
2. Create the first version:

   ```bash
   python -m api.agents.cli create-version
   python -m api.agents.cli list-versions
   ```

3. Start the API: `uvicorn api.main:create_app --factory --reload`.
4. In http://localhost:8000/docs, call `POST /plan-coach/turns` with `{"message": "<your app idea>"}`.
5. Answer each question with the same endpoint, sending back the `conversation_id` you got.

| Error | Meaning |
|-------|---------|
| `503 model_unavailable` | The agent (or the pinned version) doesn't exist yet, or sign-in or permissions failed. Run `create-version`, check `az login` |
| `404 conversation_not_found` | The `conversation_id` is unknown. Start a new conversation |
| `502 invalid_agent_output` | The agent's answer didn't match the schema, or it stopped early. Try again |

## Not in this step yet

- The React plan card in the chat UI.
- The function-calling tool, business case and industry use cases (the rest of roadmap step 3).
- Sign-in for FTE Ready users. Until then, anyone with a `conversation_id` can continue that conversation, so don't run the API on a public address yet.

## Sources

- Prompt agent quickstart: https://learn.microsoft.com/azure/foundry/agents/quickstarts/prompt-agent
- Agent runtime components (agents, versions, conversations, responses): https://learn.microsoft.com/azure/foundry/agents/concepts/runtime-components
- Structured outputs: https://learn.microsoft.com/azure/foundry/openai/how-to/structured-outputs
- Foundry roles: https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry
- Bring your own model (agent_reference in extra_body with the project's OpenAI client): https://learn.microsoft.com/azure/foundry/agents/how-to/ai-gateway
- PromptAgentDefinition (Python): https://learn.microsoft.com/python/api/azure-ai-projects/azure.ai.projects.models.promptagentdefinition
