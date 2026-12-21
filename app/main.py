from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from . import memory
from .agent import run_agent
from .config import get_settings

app = FastAPI(title="Personal Agent", version="0.1.0")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field("default", max_length=64)
    with_history: bool = True


class ChatResponse(BaseModel):
    answer: str
    tool_calls: int
    steps: list[dict]


@app.get("/")
def index() -> dict:
    s = get_settings()
    return {
        "name": "Personal Agent",
        "provider": s.provider,
        "model": s.model,
        "endpoints": ["/health", "/chat", "/memory/{session_id}"],
    }


@app.get("/health")
def health() -> dict:
    try:
        s = get_settings()
        return {"ok": True, "provider": s.provider, "model": s.model}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    s = get_settings()
    history = (
        memory.recent_messages(req.session_id, s.max_history)
        if req.with_history
        else []
    )
    result = run_agent(req.message, history=history, settings=s)

    memory.add_message(req.session_id, "user", req.message)
    memory.add_message(req.session_id, "assistant", result.answer)

    return ChatResponse(
        answer=result.answer,
        tool_calls=result.tool_calls,
        steps=[{"kind": st.kind, **st.detail} for st in result.steps],
    )


@app.get("/memory/{session_id}")
def get_memory(session_id: str, limit: int = 20) -> dict:
    return {"session_id": session_id, "messages": memory.recent_messages(session_id, limit)}


@app.delete("/memory/{session_id}")
def delete_memory(session_id: str) -> dict:
    return {"deleted": memory.clear(session_id)}
