from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import generate_api_key
from app.deps import get_db, require_admin
from app.schemas.admin import (
    ApiKeyCreateRequest,
    ApiKeyCreateResponse,
    ApiKeyOut,
    ConversationOut,
    MemoryCreateRequest,
    MemoryOut,
    StatsOut,
    UpdateUserRequest,
    UserAdminOut,
)
from database.models import ApiKey, ChatMessage, ChatRoom, Conversation, Memory, User
from database.repositories.conversation_repository import delete_conversation, list_all_conversations
from app.domain.enums import MemoryCategory, MemorySource
from app.services.memory_service import MemoryService
from database.repositories.memory_repository import delete_memory, list_all_memories

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats", response_model=StatsOut)
def stats(db: Session = Depends(get_db), _=Depends(require_admin)):
    return StatsOut(
        users=db.query(User).count(),
        active_users=db.query(User).filter(User.is_active.is_(True)).count(),
        chat_rooms=db.query(ChatRoom).count(),
        chat_messages=db.query(ChatMessage).count(),
        ai_conversations=db.query(Conversation).count(),
        memories=db.query(Memory).count(),
        api_keys=db.query(ApiKey).count(),
    )


@router.get("/users", response_model=list[UserAdminOut])
def users(db: Session = Depends(get_db), _=Depends(require_admin)):
    rows = db.query(User).order_by(User.id.desc()).all()
    return [UserAdminOut.model_validate(u) for u in rows]


@router.patch("/users/{user_id}", response_model=UserAdminOut)
def update_user(
    user_id: int,
    body: UpdateUserRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, detail="Не найден")
    if user.id == admin.id and body.is_active is False:
        raise HTTPException(400, detail="Нельзя заблокировать себя")

    if body.role is not None:
        user.role = body.role
    if body.is_active is not None:
        user.is_active = body.is_active
    if body.display_name is not None:
        user.display_name = body.display_name

    db.commit()
    db.refresh(user)
    return UserAdminOut.model_validate(user)


@router.get("/conversations", response_model=list[ConversationOut])
def conversations(db: Session = Depends(get_db), _=Depends(require_admin)):
    return [ConversationOut.model_validate(c) for c in list_all_conversations(db)]


@router.delete("/conversations/{conversation_id}")
def remove_conversation(conversation_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    if not delete_conversation(db, conversation_id):
        raise HTTPException(404, detail="Не найдено")
    return {"ok": True}


@router.get("/memories", response_model=list[MemoryOut])
def memories(db: Session = Depends(get_db), _=Depends(require_admin)):
    return [MemoryOut.model_validate(m) for m in list_all_memories(db)]


@router.post("/memories", response_model=MemoryOut)
def add_memory(body: MemoryCreateRequest, db: Session = Depends(get_db), _=Depends(require_admin)):
    user = db.query(User).filter(User.id == body.user_id).first()
    if not user:
        raise HTTPException(404, detail="Пользователь не найден")
    try:
        category = MemoryCategory(body.category)
    except ValueError:
        raise HTTPException(400, detail="Недопустимая category") from None
    row = MemoryService().create(
        db,
        user_id=body.user_id,
        text=body.memory,
        category=category,
        source=MemorySource.ADMIN,
    )
    return MemoryOut.model_validate(row)


@router.delete("/memories/{memory_id}")
def remove_memory(memory_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    if not delete_memory(db, memory_id):
        raise HTTPException(404, detail="Не найдено")
    return {"ok": True}


@router.get("/api-keys", response_model=list[ApiKeyOut])
def api_keys(db: Session = Depends(get_db), _=Depends(require_admin)):
    rows = db.query(ApiKey).order_by(ApiKey.id.desc()).all()
    result = []
    for k in rows:
        u = db.query(User).filter(User.id == k.user_id).first()
        result.append(
            ApiKeyOut(
                id=k.id,
                name=k.name,
                key_prefix=k.key_prefix,
                scopes=k.scopes,
                is_active=k.is_active,
                user_id=k.user_id,
                username=u.username if u else "?",
                last_used_at=k.last_used_at,
                created_at=k.created_at,
            )
        )
    return result


@router.post("/api-keys", response_model=ApiKeyCreateResponse)
def create_api_key(
    body: ApiKeyCreateRequest,
    user_id: int | None = Query(None),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    target_id = user_id or admin.id
    user = db.query(User).filter(User.id == target_id).first()
    if not user:
        raise HTTPException(404, detail="Пользователь не найден")

    full_key, prefix, key_hash = generate_api_key()
    row = ApiKey(
        user_id=user.id,
        name=body.name,
        key_prefix=prefix,
        key_hash=key_hash,
        scopes=body.scopes,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return ApiKeyCreateResponse(
        id=row.id,
        name=row.name,
        key=full_key,
        key_prefix=prefix,
        scopes=row.scopes,
    )


@router.delete("/api-keys/{key_id}")
def revoke_api_key(key_id: int, db: Session = Depends(get_db), _=Depends(require_admin)):
    row = db.query(ApiKey).filter(ApiKey.id == key_id).first()
    if not row:
        raise HTTPException(404, detail="Не найден")
    row.is_active = False
    db.commit()
    return {"ok": True}
