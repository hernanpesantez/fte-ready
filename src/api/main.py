"""Titan Ready API. Keyless: DefaultAzureCredential (az login locally, managed identity in Azure)."""
import os
from functools import lru_cache

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from fastapi import FastAPI
from openai import OpenAI
from pydantic import BaseModel

app = FastAPI(title="Titan Ready API")


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


@lru_cache
def get_openai_client() -> OpenAI:
    project = AIProjectClient(
        endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        credential=DefaultAzureCredential(),
    )
    return project.get_openai_client()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    response = get_openai_client().responses.create(
        model=os.environ["FOUNDRY_MODEL_DEPLOYMENT_NAME"],
        input=request.message,
    )
    return ChatResponse(reply=response.output_text)
