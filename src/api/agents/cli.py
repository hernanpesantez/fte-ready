"""Manage the Plan coach agent in Foundry. You run this on purpose; the API never does.

    python -m api.agents.cli show-schema      # print the JSON schema (no Azure needed)
    python -m api.agents.cli create-version   # save the current definition as a new version
    python -m api.agents.cli list-versions    # see the versions Foundry has

AI-103 (generative AI and agentic solutions): agent versions are immutable. Changing the
instructions, model or output schema means creating a new version. Keeping this a manual
step means restarting the API never changes the agent behind it, and you always know
which version you are testing.
"""

import argparse
import json
import sys
from collections.abc import Sequence

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

from api.agents.plan_coach import SCHEMA_VERSION, build_definition, output_schema
from api.config import get_settings


def _project_client() -> AIProjectClient:
    settings = get_settings()
    # Keyless: your `az login` locally, the managed identity in Azure.
    return AIProjectClient(
        endpoint=settings.foundry_project_endpoint, credential=DefaultAzureCredential()
    )


def create_version(project: AIProjectClient, agent_name: str, deployment: str) -> str:
    """Save the definition in plan_coach.py as a new version. Returns the version."""
    agent = project.agents.create_version(
        agent_name=agent_name,
        definition=build_definition(deployment),
        description="FTE Ready stage 1: interviews the engineer and returns a one-page plan.",
        metadata={"app": "fte-ready", "stage": "plan", "schema_version": SCHEMA_VERSION},
    )
    return str(agent.version)


def list_versions(project: AIProjectClient, agent_name: str) -> list[str]:
    return [
        f"{v.version}\t{v.created_at}\t{(v.metadata or {}).get('schema_version', '-')}"
        for v in project.agents.list_versions(agent_name=agent_name, order="desc")
    ]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m api.agents.cli", description=__doc__)
    parser.add_argument("command", choices=["show-schema", "create-version", "list-versions"])
    args = parser.parse_args(argv)

    if args.command == "show-schema":
        print(json.dumps(output_schema(), indent=2))
        return 0

    settings = get_settings()
    with _project_client() as project:
        if args.command == "create-version":
            version = create_version(
                project, settings.plan_coach_agent_name, settings.foundry_model_deployment_name
            )
            print(f"Created {settings.plan_coach_agent_name} version {version}")
        else:
            print("version\tcreated_at\tschema_version")
            for line in list_versions(project, settings.plan_coach_agent_name):
                print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
