"""The agent CLI: versions are created only when you ask, with the current definition."""

import json
from typing import Any
from unittest.mock import MagicMock

import pytest

from api.agents import cli
from api.agents.plan_coach import SCHEMA_VERSION, output_schema


def test_show_schema_needs_no_azure(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["show-schema"]) == 0
    assert json.loads(capsys.readouterr().out) == output_schema()


def test_create_version_sends_the_definition() -> None:
    project = MagicMock()
    project.agents.create_version.return_value = MagicMock(version="4")

    assert cli.create_version(project, "plan-coach", "chat") == "4"

    kwargs: dict[str, Any] = project.agents.create_version.call_args.kwargs
    assert kwargs["agent_name"] == "plan-coach"
    assert kwargs["definition"].as_dict()["model"] == "chat"
    assert kwargs["metadata"]["schema_version"] == SCHEMA_VERSION


def test_list_versions_formats_each_version() -> None:
    project = MagicMock()
    project.agents.list_versions.return_value = [
        MagicMock(version="2", created_at=200, metadata={"schema_version": "1"}),
        MagicMock(version="1", created_at=100, metadata=None),
    ]

    assert cli.list_versions(project, "plan-coach") == ["2\t200\t1", "1\t100\t-"]
