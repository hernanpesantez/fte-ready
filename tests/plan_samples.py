"""Sample Plan coach output, shared by the tests."""

from typing import Any


def sample_plan() -> dict[str, Any]:
    return {
        "problem": "Help desk staff answer the same IT questions every day.",
        "users": "About 200 employees and 5 help desk agents.",
        "features": [
            {
                "story": "As an employee, I want to ask an IT question in chat, so that I "
                "get an answer without a ticket.",
                "done_when": "A question about VPN setup gets an answer from the IT wiki.",
            },
            {
                "story": "As an agent, I want unanswered questions turned into tickets, so "
                "that nothing is lost.",
                "done_when": "An unanswered question creates a ticket with the chat attached.",
            },
            {
                "story": "As an admin, I want to see the top questions each week, so that I "
                "can improve the wiki.",
                "done_when": "A weekly report lists the 10 most asked questions.",
            },
        ],
        "constraints": {
            "data": "Internal IT wiki pages; no personal data.",
            "users": "About 200",
            "region": "Not decided yet",
            "budget": "Not decided yet",
        },
        "azure_services": [
            {"name": "Azure AI Search", "why": "Indexes the IT wiki for grounded answers."}
        ],
        "fte_skills": [
            {"id": "ai-103-genai-agents", "why": "Builds a grounded agent over the wiki."}
        ],
        "open_questions": ["Which Azure region?", "What is the monthly budget?"],
    }


def plan_turn() -> dict[str, Any]:
    return {"kind": "plan", "question": None, "plan": sample_plan()}


def question_turn(question: str = "Who will use the app?") -> dict[str, Any]:
    return {"kind": "question", "question": question, "plan": None}
