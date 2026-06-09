from sqlalchemy.orm import Session

from app.domain.enums import MemoryCategory, MemorySource
from app.services.memory_graph_service import MemoryGraphService
from database.repositories import memory_repository as repo


class MemoryService:
    def __init__(self) -> None:
        self._graph = MemoryGraphService()
    def list_for_user(self, db: Session, user_id: int, limit: int = 30):
        return repo.get_memories(db, user_id=user_id, limit=limit)

    def create(
        self,
        db: Session,
        *,
        user_id: int,
        text: str,
        category: MemoryCategory = MemoryCategory.FACT,
        source: MemorySource = MemorySource.MANUAL,
    ):
        if repo.memory_exists(db, user_id, text):
            existing = (
                repo.get_memories(db, user_id=user_id, limit=100)
            )
            for row in existing:
                if row.memory.strip().lower() == text.strip().lower():
                    return row
        row = repo.create_memory(
            db,
            memory=text.strip(),
            user_id=user_id,
            category=category.value,
            source=source.value,
        )
        self._graph.sync_wiki_links(db, user_id=user_id, node_id=row.id, body=text.strip())
        return row

    def delete(self, db: Session, memory_id: int, user_id: int | None = None) -> bool:
        if user_id is not None:
            row = repo.get_memory(db, memory_id, user_id=user_id)
            if not row:
                return False
        return repo.delete_memory(db, memory_id)

    def memory_lines(self, db: Session, user_id: int, limit: int = 30) -> list[str]:
        lines = self._graph.graph_context_lines(db, user_id, limit=limit)
        if lines:
            return lines
        rows = self.list_for_user(db, user_id, limit=limit)
        return [f"[{r.category}] {r.memory}" for r in rows]
