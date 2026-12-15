"""The FTE badge items a plan can say it covers.

The Plan coach must pick from this list; it cannot invent an item. The JSON schema turns
the ids into an enum, so structured output rejects anything else.

Source: the README sections "What is Titan" and "FTE badge requirements", which come from
the public program page (https://skillupwithlevelup.com/frontier, read December 15, 2026).
AI-103 is split into its five skill areas, with the names and weights the README lists,
because one AI-103 entry would say too little about a plan. Change this file
when the program page changes, then create a new agent version (see docs/plan-coach.md).
"""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class FteSkill:
    id: str
    name: str
    milestone: Literal["Certifications", "Project Ready", "Frontier CoE and Hypervelocity"]
    required: bool


FTE_SKILLS: tuple[FteSkill, ...] = (
    FteSkill("gh-300", "GH-300: GitHub Copilot", "Certifications", True),
    FteSkill("gh-600", "GH-600: Agentic AI Developer (instead of GH-300)", "Certifications", True),
    FteSkill(
        "ai-103-plan-manage",
        "AI-103: Plan and manage an Azure AI solution (25-30%)",
        "Certifications",
        True,
    ),
    FteSkill(
        "ai-103-genai-agents",
        "AI-103: Generative AI and agentic solutions (30-35%)",
        "Certifications",
        True,
    ),
    FteSkill("ai-103-vision", "AI-103: Computer vision solutions (10-15%)", "Certifications", True),
    FteSkill(
        "ai-103-text-speech",
        "AI-103: Text analysis and speech solutions (10-15%)",
        "Certifications",
        True,
    ),
    FteSkill(
        "ai-103-info-extraction",
        "AI-103: Information extraction solutions (10-15%)",
        "Certifications",
        True,
    ),
    FteSkill("ab-100", "AB-100: Agentic AI Business Solutions Architect", "Certifications", True),
    FteSkill(
        "microsoft-iq",
        "Activate organizational intelligence with Microsoft IQ",
        "Project Ready",
        True,
    ),
    FteSkill(
        "work-iq-copilot",
        "Build Frontier Firm productivity with Work IQ, Copilot and agents",
        "Project Ready",
        True,
    ),
    FteSkill("accelerate-agentic-ai", "Accelerate Agentic AI", "Project Ready", True),
    FteSkill("fabric-iq", "Microsoft Fabric IQ and Data Agents", "Project Ready", True),
    FteSkill(
        "agent-365",
        "Implement Agent 365 to observe, govern and secure AI apps, Copilot and agents",
        "Project Ready",
        True,
    ),
    FteSkill(
        "hve",
        "Hypervelocity Engineering Framework assessment",
        "Frontier CoE and Hypervelocity",
        True,
    ),
    FteSkill("ai-coe", "Create AI Center of Excellence", "Frontier CoE and Hypervelocity", False),
    FteSkill(
        "industry-expertise",
        "Industry Expertise for building AI agents",
        "Frontier CoE and Hypervelocity",
        False,
    ),
)

FTE_SKILL_IDS: tuple[str, ...] = tuple(skill.id for skill in FTE_SKILLS)


def catalog_for_instructions() -> str:
    """One line per item, for the agent's instructions: `id: name`."""
    return "\n".join(f"- {skill.id}: {skill.name}" for skill in FTE_SKILLS)
