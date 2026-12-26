"""HTTP API for JimmyAstroApp chat and chart tools."""
from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .chat import answer_chat
from .glossary import get_glossary
from .tools import TOOL_SCHEMAS, call_tool

load_dotenv()

app = FastAPI(title="JimmyAstroApp", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    birth: dict[str, Any]
    message: str
    settings: dict[str, Any] | None = None
    history: list[dict[str, str]] = Field(default_factory=list)
    use_ai: bool = False
    mode_preference: str = "coaching"  # coaching | traditional


class ToolRequest(BaseModel):
    birth: dict[str, Any]
    settings: dict[str, Any] | None = None
    at: str | None = None
    minutes: float | None = None


@app.get("/api/health")
def health() -> dict[str, str | bool]:
    key = os.getenv("JIMMY_AI_API_KEY") or os.getenv("OPENAI_API_KEY")
    return {"status": "ok", "app": "JimmyAstroApp", "ai_configured": bool(key)}


@app.get("/api/tools")
def list_tools() -> dict[str, Any]:
    return {"tools": TOOL_SCHEMAS}


@app.post("/api/tools/{name}")
def run_tool(name: str, payload: ToolRequest) -> dict[str, Any]:
    try:
        return call_tool(name, payload.birth, payload.settings, at=payload.at, minutes=payload.minutes)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/glossary")
def glossary(term: str | None = None) -> dict[str, Any]:
    return get_glossary(term)


@app.post("/api/report")
def report(payload: ToolRequest) -> dict[str, Any]:
    try:
        return call_tool("get_dual_mode_report", payload.birth, payload.settings)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/chat")
def chat(payload: ChatRequest) -> dict[str, Any]:
    try:
        return answer_chat(
            payload.birth,
            payload.message,
            payload.settings,
            payload.history,
            payload.use_ai,
            mode_preference=payload.mode_preference,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def main() -> None:
    import uvicorn
    host = os.getenv("JIMMY_API_HOST", "127.0.0.1")
    port = int(os.getenv("JIMMY_API_PORT", "8010"))
    uvicorn.run("backend.app:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
