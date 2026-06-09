from sqlalchemy.orm import Session

from database.models import Memory, MemoryLink


def list_nodes(db: Session, *, user_id: int) -> list[Memory]:
    return (
        db.query(Memory)
        .filter(Memory.user_id == user_id)
        .order_by(Memory.parent_id.asc().nullsfirst(), Memory.title.asc(), Memory.id.asc())
        .all()
    )


def list_links(db: Session, *, user_id: int) -> list[MemoryLink]:
    return db.query(MemoryLink).filter(MemoryLink.user_id == user_id).all()


def get_node(db: Session, node_id: int, *, user_id: int) -> Memory | None:
    return (
        db.query(Memory)
        .filter(Memory.id == node_id, Memory.user_id == user_id)
        .first()
    )


def find_by_title(db: Session, *, user_id: int, title: str) -> Memory | None:
    normalized = title.strip().lower()
    rows = db.query(Memory).filter(Memory.user_id == user_id).all()
    for row in rows:
        if (row.title or "").strip().lower() == normalized:
            return row
    return None


def create_link(
    db: Session,
    *,
    user_id: int,
    source_id: int,
    target_id: int,
    relation: str = "related",
) -> MemoryLink | None:
    if source_id == target_id:
        return None
    existing = (
        db.query(MemoryLink)
        .filter(
            MemoryLink.source_id == source_id,
            MemoryLink.target_id == target_id,
            MemoryLink.relation == relation,
        )
        .first()
    )
    if existing:
        return existing
    link = MemoryLink(
        user_id=user_id,
        source_id=source_id,
        target_id=target_id,
        relation=relation,
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


def delete_link(db: Session, link_id: int, *, user_id: int) -> bool:
    row = (
        db.query(MemoryLink)
        .filter(MemoryLink.id == link_id, MemoryLink.user_id == user_id)
        .first()
    )
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def delete_links_for_node(db: Session, node_id: int) -> None:
    db.query(MemoryLink).filter(
        (MemoryLink.source_id == node_id) | (MemoryLink.target_id == node_id)
    ).delete(synchronize_session=False)
    db.commit()


def set_parent_branch(
    db: Session,
    *,
    node_id: int,
    parent_id: int | None,
    user_id: int,
) -> Memory | None:
    node = get_node(db, node_id, user_id=user_id)
    if not node:
        return None
    if parent_id is not None:
        if parent_id == node_id:
            return None
        parent = get_node(db, parent_id, user_id=user_id)
        if not parent:
            return None
    node.parent_id = parent_id
    db.commit()
    db.refresh(node)
    if parent_id is not None:
        create_link(
            db,
            user_id=user_id,
            source_id=parent_id,
            target_id=node_id,
            relation="branch",
        )
    return node
