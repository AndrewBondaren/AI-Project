from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.api.deps import get_container
from app.application.cancellation.cancellationRegistry import cancellation_registry
from app.application.engine.repair.repairMode import RepairMode
from app.application.events.sseEvents import ErrorEvent
from app.application.llm.language import Language
from app.core.appSettings import app_settings


router = APIRouter()
_CHAT_UNAVAILABLE = "Чат временно недоступен."


class ChatSettings(BaseModel):
    max_tokens:        int
    repair_iterations: int
    repair_mode:       RepairMode
    language:          Language
    max_passes:        int


class ChatRequest(BaseModel):
    llm_provider: str
    model: str
    session_id: str
    meta: dict
    message: str
    request_id: str
    resume: bool = False
    task_type: str | None = None


class ChatResponse(BaseModel):
    ok: bool = True
    response: Any = None
    error: str | None = None


def get_message_repository(container=Depends(get_container)):
    return container.message_repository()


def get_session_repository(container=Depends(get_container)):
    return container.session_repository()


def get_pending_repository(container=Depends(get_container)):
    return container.pending_repository()


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/chat/history")
async def get_history(
    session_id: str,
    limit: int | None = None,
    repo = Depends(get_message_repository),
):
    return await repo.get_history(session_id, limit=limit)


@router.get("/chat/settings")
def get_chat_settings() -> ChatSettings:
    return ChatSettings(
        max_tokens=app_settings.max_tokens,
        repair_iterations=app_settings.repair_iterations,
        repair_mode=app_settings.repair_mode,
        language=app_settings.language,
        max_passes=app_settings.max_passes,
    )


@router.put("/chat/settings")
def update_chat_settings(data: ChatSettings) -> ChatSettings:
    app_settings.update(
        max_tokens=data.max_tokens,
        repair_iterations=data.repair_iterations,
        repair_mode=data.repair_mode,
        language=data.language,
        max_passes=data.max_passes,
    )
    return get_chat_settings()


@router.get("/chat/pending")
async def get_pending(
    session_id: str,
    pending_repo = Depends(get_pending_repository),
):
    pending = await pending_repo.get(session_id)
    if pending is None:
        return None
    return {"player_input": pending.player_input}


@router.delete("/chat/stream/{request_id}")
async def cancel_stream(request_id: str):
    cancellation_registry.cancel(request_id)
    return {"ok": True}


@router.post("/chat", response_model=ChatResponse)
async def chat(data: ChatRequest, session_repo=Depends(get_session_repository)) -> ChatResponse:
    if await session_repo.get_by_id(data.session_id) is None:
        return ChatResponse(ok=False, error=f"Session '{data.session_id}' not found")
    return ChatResponse(ok=False, error=_CHAT_UNAVAILABLE)


@router.post("/chat/stream")
async def chat_stream(data: ChatRequest, session_repo=Depends(get_session_repository)):
    message = _CHAT_UNAVAILABLE
    if await session_repo.get_by_id(data.session_id) is None:
        message = f"Session {data.session_id!r} not found"

    async def error_event():
        yield f"data: {ErrorEvent(message=message).model_dump_json()}\n\n"

    return StreamingResponse(
        error_event(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
