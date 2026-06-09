from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import SECRET_KEY
from app.core.security import ALGORITHM
from app.deps import get_current_user, get_db
from app.schemas.auth import UserPublic
from app.schemas.messenger import (
    CreateDirectChatRequest,
    CreateGroupRequest,
    MessageOut,
    RoomOut,
    SendMessageRequest,
)
from app.ws.manager import ws_manager
from database.models import ChatMember, User
from database.repositories import messenger_repository as repo
from database.repositories.user_repository import get_user_by_username

router = APIRouter(prefix="/api/messenger", tags=["messenger"])


def _room_to_out(db: Session, room, current_user_id: int) -> RoomOut:
    members = [UserPublic.model_validate(m.user) for m in room.members]
    last = repo.get_last_message_preview(db, room.id)
    return RoomOut(
        id=room.id,
        name=room.name,
        is_group=room.is_group,
        members=members,
        last_message=last.body[:80] if last else None,
        last_message_at=last.created_at if last else None,
        unread_count=0,
    )


@router.get("/users", response_model=list[UserPublic])
def list_users(
    q: str = "",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(User).filter(User.is_active.is_(True), User.id != user.id)
    if q:
        like = f"%{q}%"
        query = query.filter(
            (User.username.ilike(like)) | (User.display_name.ilike(like))
        )
    return [UserPublic.model_validate(u) for u in query.limit(50).all()]


@router.get("/rooms", response_model=list[RoomOut])
def list_rooms(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rooms = repo.get_user_rooms(db, user.id)
    return [_room_to_out(db, r, user.id) for r in rooms]


@router.post("/rooms/direct", response_model=RoomOut)
def create_direct(
    body: CreateDirectChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    other = get_user_by_username(db, body.username.strip())
    if not other:
        raise HTTPException(404, detail="Пользователь не найден")
    if other.id == user.id:
        raise HTTPException(400, detail="Нельзя создать чат с самим собой")

    try:
        room = repo.create_direct_room(db, user, other)
    except ValueError as exc:
        raise HTTPException(400, detail=str(exc)) from exc

    room = repo.get_room(db, room.id)
    return _room_to_out(db, room, user.id)


@router.post("/rooms/group", response_model=RoomOut)
def create_group(
    body: CreateGroupRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    members = []
    for name in body.usernames:
        u = get_user_by_username(db, name)
        if u:
            members.append(u)
    if not members:
        raise HTTPException(400, detail="Нет валидных участников")
    room = repo.create_group_room(db, body.name, user, members)
    room = repo.get_room(db, room.id)
    return _room_to_out(db, room, user.id)


@router.get("/rooms/{room_id}/messages", response_model=list[MessageOut])
def get_messages(
    room_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not repo.user_in_room(db, room_id, user.id):
        raise HTTPException(403, detail="Нет доступа к чату")
    messages = repo.get_messages(db, room_id)
    return [
        MessageOut(
            id=m.id,
            room_id=m.room_id,
            body=m.body,
            sender=UserPublic.model_validate(m.sender),
            created_at=m.created_at,
        )
        for m in messages
    ]


@router.post("/rooms/{room_id}/messages", response_model=MessageOut)
async def send_message(
    room_id: int,
    body: SendMessageRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not repo.user_in_room(db, room_id, user.id):
        raise HTTPException(403, detail="Нет доступа к чату")

    msg = repo.save_message(db, room_id, user.id, body.body)

    out = MessageOut(
        id=msg.id,
        room_id=msg.room_id,
        body=msg.body,
        sender=UserPublic.model_validate(user),
        created_at=msg.created_at,
    )

    room = repo.get_room(db, room_id)
    member_ids = [m.user_id for m in room.members]
    await ws_manager.broadcast_room(
        member_ids,
        {"type": "message", "payload": out.model_dump(mode="json")},
    )
    return out


def _user_from_ws_token(token: str, db: Session) -> User | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        return get_user_by_username(db, username)
    except JWTError:
        return None


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = ""):
    from database.database import SessionLocal

    db = SessionLocal()
    user = None
    try:
        user = _user_from_ws_token(token, db)
        if not user:
            await websocket.close(code=4401)
            return

        await ws_manager.connect(user.id, websocket)
        await websocket.send_json({"type": "connected", "user_id": user.id})

        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        if user:
            ws_manager.disconnect(user.id, websocket)
    finally:
        db.close()
