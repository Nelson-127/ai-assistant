from sqlalchemy.orm import Session, joinedload

from database.models import ChatMember, ChatMessage, ChatRoom, User


def get_user_rooms(db: Session, user_id: int) -> list[ChatRoom]:
    return (
        db.query(ChatRoom)
        .join(ChatMember)
        .filter(ChatMember.user_id == user_id)
        .options(joinedload(ChatRoom.members).joinedload(ChatMember.user))
        .order_by(ChatRoom.id.desc())
        .all()
    )


def find_direct_room(db: Session, user_a: int, user_b: int) -> ChatRoom | None:
    if user_a == user_b:
        return None

    rooms_a = db.query(ChatMember.room_id).filter(ChatMember.user_id == user_a)
    rooms_b = db.query(ChatMember.room_id).filter(ChatMember.user_id == user_b)
    common_ids = [r[0] for r in rooms_a.intersect(rooms_b).all()]
    if not common_ids:
        return None

    for room_id in common_ids:
        room = (
            db.query(ChatRoom)
            .filter(ChatRoom.is_group.is_(False), ChatRoom.id == room_id)
            .first()
        )
        if not room:
            continue

        member_ids = {
            m.user_id
            for m in db.query(ChatMember).filter(ChatMember.room_id == room_id).all()
        }
        if member_ids == {user_a, user_b}:
            return room

    return None


def create_direct_room(db: Session, user_a: User, user_b: User) -> ChatRoom:
    if user_a.id == user_b.id:
        raise ValueError("Нельзя создать чат с самим собой")

    existing = find_direct_room(db, user_a.id, user_b.id)
    if existing:
        return existing

    room = ChatRoom(
        name=f"{user_a.display_name} ↔ {user_b.display_name}",
        is_group=False,
    )
    db.add(room)
    db.flush()

    for uid in {user_a.id, user_b.id}:
        db.add(ChatMember(room_id=room.id, user_id=uid))

    db.commit()
    db.refresh(room)
    return room


def create_group_room(
    db: Session, name: str, creator: User, members: list[User]
) -> ChatRoom:
    room = ChatRoom(name=name, is_group=True)
    db.add(room)
    db.flush()

    all_users = {creator.id: creator}
    for m in members:
        all_users[m.id] = m

    for u in all_users.values():
        db.add(ChatMember(room_id=room.id, user_id=u.id))

    db.commit()
    db.refresh(room)
    return room


def user_in_room(db: Session, room_id: int, user_id: int) -> bool:
    return (
        db.query(ChatMember)
        .filter(ChatMember.room_id == room_id, ChatMember.user_id == user_id)
        .first()
        is not None
    )


def get_room(db: Session, room_id: int) -> ChatRoom | None:
    return (
        db.query(ChatRoom)
        .options(joinedload(ChatRoom.members).joinedload(ChatMember.user))
        .filter(ChatRoom.id == room_id)
        .first()
    )


def get_messages(db: Session, room_id: int, limit: int = 100) -> list[ChatMessage]:
    rows = (
        db.query(ChatMessage)
        .options(joinedload(ChatMessage.sender))
        .filter(ChatMessage.room_id == room_id)
        .order_by(ChatMessage.id.desc())
        .limit(limit)
        .all()
    )
    return list(reversed(rows))


def save_message(db: Session, room_id: int, sender_id: int, body: str) -> ChatMessage:
    msg = ChatMessage(room_id=room_id, sender_id=sender_id, body=body)
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def get_last_message_preview(db: Session, room_id: int) -> ChatMessage | None:
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.room_id == room_id)
        .order_by(ChatMessage.id.desc())
        .first()
    )
