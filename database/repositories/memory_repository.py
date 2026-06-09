from sqlalchemy.orm import Session

from database.models import Memory


def _title_from_body(memory: str) -> str:
    line = (memory or "").strip().split("\n", 1)[0]
    if len(line) > 80:
        return line[:77] + "..."
    return line or "Заметка"


def create_memory(
    db: Session,
    *,
    memory: str,
    user_id: int,
    category: str = "fact",
    source: str = "manual",
    title: str | None = None,
    parent_id: int | None = None,
    canvas_x: float = 0.0,
    canvas_y: float = 0.0,
) -> Memory:
    item = Memory(
        title=title or _title_from_body(memory),
        memory=memory,
        user_id=user_id,
        category=category,
        source=source,
        parent_id=parent_id,
        canvas_x=canvas_x,
        canvas_y=canvas_y,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_memories(
    db: Session,
    *,
    user_id: int,
    limit: int = 30,
) -> list[Memory]:
    return (
        db.query(Memory)
        .filter(Memory.user_id == user_id)
        .order_by(Memory.updated_at.desc(), Memory.id.desc())
        .limit(limit)
        .all()
    )


def list_all_memories(db: Session, limit: int = 500) -> list[Memory]:
    return (
        db.query(Memory).order_by(Memory.id.desc()).limit(limit).all()
    )


def get_memory(db: Session, memory_id: int, user_id: int | None = None) -> Memory | None:
    q = db.query(Memory).filter(Memory.id == memory_id)
    if user_id is not None:
        q = q.filter(Memory.user_id == user_id)
    return q.first()


def delete_memory(db: Session, memory_id: int) -> bool:
    from database.repositories.memory_graph_repository import delete_links_for_node

    row = db.query(Memory).filter(Memory.id == memory_id).first()
    if not row:
        return False
    delete_links_for_node(db, memory_id)
    db.query(Memory).filter(Memory.parent_id == memory_id).update(
        {Memory.parent_id: None}, synchronize_session=False
    )
    db.delete(row)
    db.commit()
    return True


def memory_exists(db: Session, user_id: int, text: str) -> bool:
    normalized = text.strip().lower()
    rows = (
        db.query(Memory.memory)
        .filter(Memory.user_id == user_id)
        .all()
    )
    return any(r[0].strip().lower() == normalized for r in rows)
