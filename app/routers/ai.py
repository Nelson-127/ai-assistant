import json

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import CHAT_HISTORY_API_LIMIT
from app.deps import get_current_user, get_db, get_user_from_api_key
from app.schemas.ai import (
    ChatRequest,
    ChatResponse,
    ConversationOut,
    MemoryCreateRequest,
    MemoryOut,
    MemoryUpdateRequest,
)
from app.prompts.lewis_system import normalize_brand_names
from app.services.chat_service import LewisChatService
from app.services.memory_graph_service import MemoryGraphService
from app.services.memory_extractor import try_extract_memories
from app.services.memory_service import MemoryService
from app.services.ollama_client import OllamaUnavailableError
from database.repositories import conversation_repository as conv_repo
from database.repositories import memory_repository as mem_repo

router = APIRouter(prefix="/api/ai", tags=["ai"])

_chat_service = LewisChatService()
_memory_service = MemoryService()


def _handle_chat(
    body: ChatRequest,
    user_id: int | None,
    db: Session,
    background_tasks: BackgroundTasks,
) -> ChatResponse:
    try:
        result = _chat_service.chat(
            db, user_id=user_id, message=body.message, model=body.model
        )
    except OllamaUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    _chat_service.persist_exchange(
        db,
        user_id=user_id,
        user_message=body.message,
        assistant_message=result["answer"],
        model=result["model"],
    )

    if user_id is not None:
        background_tasks.add_task(
            try_extract_memories,
            user_id,
            body.message,
            result["answer"],
        )

    return ChatResponse(**result)


@router.post("/chat", response_model=ChatResponse)
def chat_session(
    body: ChatRequest,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _handle_chat(body, user.id, db, background_tasks)


@router.post("/external/chat", response_model=ChatResponse)
def chat_api(
    body: ChatRequest,
    background_tasks: BackgroundTasks,
    user=Depends(get_user_from_api_key),
    db: Session = Depends(get_db),
):
    return _handle_chat(body, user.id, db, background_tasks)


@router.post("/chat/stream")
def chat_stream(
    body: ChatRequest,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        used_model, stream = _chat_service.chat_stream(
            db, user_id=user.id, message=body.message, model=body.model
        )
    except OllamaUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    user_id = user.id
    user_message = body.message

    def event_generator():
        from database.database import SessionLocal

        full_parts: list[str] = []
        try:
            for chunk in stream:

                piece = chunk.get("message", {}).get("content") or ""
                if piece:
                    full_parts.append(piece)
                    payload = json.dumps({"delta": piece, "model": used_model})
                    yield f"data: {payload}\n\n"

            answer = normalize_brand_names("".join(full_parts))
            write_db = SessionLocal()
            try:
                _chat_service.persist_exchange(
                    write_db,
                    user_id=user_id,
                    user_message=user_message,
                    assistant_message=answer,
                    model=used_model,
                )
            finally:
                write_db.close()
            background_tasks.add_task(
                try_extract_memories, user_id, user_message, answer
            )
            yield f"data: {json.dumps({'done': True, 'model': used_model})}\n\n"
        except Exception as exc:
            err = json.dumps({"error": str(exc)})
            yield f"data: {err}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/history", response_model=list[ConversationOut])
def history(user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows = conv_repo.get_last_conversations(
        db, CHAT_HISTORY_API_LIMIT, user_id=user.id
    )
    return [ConversationOut.model_validate(r) for r in rows]


@router.get("/memories", response_model=list[MemoryOut])
def list_memories(user=Depends(get_current_user), db: Session = Depends(get_db)):
    rows = _memory_service.list_for_user(db, user.id)
    return [MemoryOut.model_validate(r) for r in rows]


@router.post("/memories", response_model=MemoryOut)
def create_memory(
    body: MemoryCreateRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.domain.enums import MemoryCategory, MemorySource

    try:
        category = MemoryCategory(body.category)
    except ValueError:
        raise HTTPException(400, detail="Недопустимая category") from None

    row = MemoryGraphService().create_node(
        db,
        user_id=user.id,
        body=body.memory,
        title=body.title,
        category=category.value,
        source=MemorySource.API.value,
        parent_id=body.parent_id,
    )
    return MemoryOut.model_validate(row)


@router.delete("/memories/{memory_id}")
def remove_memory(
    memory_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not _memory_service.delete(db, memory_id, user_id=user.id):
        raise HTTPException(404, detail="Память не найдена")
    return {"ok": True}


@router.patch("/memories/{memory_id}", response_model=MemoryOut)
def update_memory(
    memory_id: int,
    body: MemoryUpdateRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not mem_repo.get_memory(db, memory_id, user_id=user.id):
        raise HTTPException(404, detail="Память не найдена")
    fields = body.model_dump(exclude_unset=True)
    updated = MemoryGraphService().update_node(
        db,
        user_id=user.id,
        node_id=memory_id,
        body=body.memory,
        title=body.title,
        category=body.category,
        parent_id=body.parent_id,
        parent_id_set="parent_id" in fields,
    )
    if not updated:
        raise HTTPException(404, detail="Память не найдена")
    return MemoryOut.model_validate(updated)
