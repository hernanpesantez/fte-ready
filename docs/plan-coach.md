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
| Reading a reply | `src/api/agents/plan_coach_output.py` | Tidies harmless slips, checks the rules, and names what failed |
| FTE items | `src/api/agents/fte_skills.py` | The list the coach must pick from. It becomes an `enum` in the schema |
| Versions | `src/api/agents/cli.py` | You create versions on purpose. The API never does |
| Conversation | `src/api/services/plan_coach.py` | History is kept in Foundry as a **conversation**; the API keeps only its id |
| HTTP | `POST /plan-coach/turns` | One message in, one turn out |

### Agent versions

In Foundry Agent Service an agent is a named definition with **versions**. A version can't be changed: a new model, new instructions or a new schema means a new version. Calls name the agent with an `agent_reference`; with no version they get the latest, with a version they get exactly that one.

That is why creating a version is a command you run, not something the API does at startup: restarting the API never changes the agent behind it, and you always know which version you are testing. To keep a known version while you try a new one, set `PLAN_COACH_AGENT_VERSION` in `.env`.

### Structured output, then validation

The definition asks for structured output with a strict JSON schema. Strict mode has rules: every property is required (optional ones are a union with `null`), `additionalProperties` is `false`, and keywords such as `minItems` or `maxLength` are not supported. So "3 to 5 features" can't be in the schema. It is written in the field descriptions (strict mode keeps those) and in the instructions, and Pydantic checks it when the reply comes back.

Learn's structured outputs page says structured outputs aren't supported with Foundry Agent Service. Foundry accepted the `text` setting on `create-version`, but the app doesn't count on the model following the schema, so every reply goes through `plan_coach_output.py`:

1. **Tidy.** Slips that leave the meaning clear are fixed and named in the log: a code fence around the JSON, a missing `plan` or `question` key, or a draft plan sent along with a question (`kind` decides, so the plan is dropped).
2. **Check.** The reply must pass the Pydantic models.
3. **Name the failure.** Each problem is logged as a field path and a rule name, for example `{"location": "$.plan.features", "rule": "too_short", "min_length": 3, "actual_length": 2}`. The log never holds the reply's text, because a reply can repeat what the engineer typed.
4. **Ask once more.** With `PLAN_COACH_FORMAT_RETRIES=1` (the default), the API sends the coach a note naming the broken rules and asks it to answer again. The note is fixed text from the app, never words from the reply. If that answer fails too, the API returns `502 invalid_agent_output`.

The retry has a cost: one more model call (tokens and time), and the note and the second answer stay in the conversation, which the coach reads on later turns. Set `PLAN_COACH_FORMAT_RETRIES=0` to turn it off and see every failure as a 502.

| Log message | Level | What it tells you |
|-------------|-------|-------------------|
| `Agent output tidied` | INFO | A slip was fixed; `fixes` names it |
| `Agent output failed validation` | WARNING | `errors` lists each broken rule; `will_retry` says whether the API asks again; `response_id` and `agent_version` say which reply |
| `Agent response not completed` | WARNING | The reply stopped early (`status`), for example it ran out of tokens. Not retried |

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
| `502 invalid_agent_output` | The agent's answer broke a format rule (also after the retry), or it stopped early. The log line says which rule. Try again |

## Compare two versions

Each change to the instructions or schema is a new version. `SCHEMA_VERSION` in `plan_coach.py` is the app's own label for the schema, saved as metadata; the version number is Foundry's.

1. `python -m api.agents.cli create-version`, then `python -m api.agents.cli list-versions`.
2. Leave `PLAN_COACH_AGENT_VERSION` empty to call the newest version, or set it, for example to `1`, to call that one. Restart the API after changing `.env`.
3. The `agent.version` field in every `/plan-coach/turns` response says which version answered.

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
