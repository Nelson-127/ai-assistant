from sqlalchemy.orm import Session

from database.models import Conversation


def get_last_conversations(
    db: Session,
    limit: int = 10,
    *,
    user_id: int | None = None,
) -> list[Conversation]:
    q = db.query(Conversation)
    if user_id is not None:
        q = q.filter(Conversation.user_id == user_id)

    conversations = q.order_by(Conversation.id.desc()).limit(limit).all()
    return list(reversed(conversations))


def save_conversation(
    db: Session,
    *,
    user_message: str,
    assistant_message: str,
    user_id: int | None = None,
    model: str = "qwen3:4b",
) -> Conversation:
    conversation = Conversation(
        user_message=user_message,
        assistant_message=assistant_message,
        user_id=user_id,
        model=model,
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def list_all_conversations(db: Session, limit: int = 200) -> list[Conversation]:
    return (
        db.query(Conversation)
        .order_by(Conversation.id.desc())
        .limit(limit)
        .all()
    )


def delete_conversation(db: Session, conversation_id: int) -> bool:
    row = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True
