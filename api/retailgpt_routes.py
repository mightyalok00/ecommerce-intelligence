"""Optional authenticated RetailGPT API. Disabled unless a separate token is configured."""
import os
import secrets
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.retailgpt import respond

router = APIRouter()


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=1000)
    use_llm: bool = True


@router.post("/chat")
def chat(request: ChatRequest, authorization: Annotated[str | None, Header()] = None):
    token = os.getenv("RETAILGPT_API_TOKEN", "")
    if not token:
        raise HTTPException(503, "Chat API is disabled.")
    expected = "Bearer " + token
    if not authorization or not secrets.compare_digest(authorization.encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(401, "Authentication required.")
    return asdict(respond(request.question, use_llm=request.use_llm))
