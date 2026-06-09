from sqlalchemy.orm import Session

from app.services.wiki_links import parse_wiki_targets
from database.models import Memory
from database.repositories import memory_graph_repository as graph_repo
from database.repositories import memory_repository as mem_repo


def _default_title(body: str) -> str:
    line = (body or "").strip().split("\n", 1)[0]
    if len(line) > 80:
        return line[:77] + "..."
    return line or "Новая заметка"


class MemoryGraphService:
    def get_graph(self, db: Session, user_id: int) -> dict:
        nodes = graph_repo.list_nodes(db, user_id=user_id)
        links = graph_repo.list_links(db, user_id=user_id)
        return {
            "nodes": [_node_dict(n) for n in nodes],
            "edges": [
                {
                    "id": link.id,
                    "source": link.source_id,
                    "target": link.target_id,
                    "relation": link.relation,
                }
                for link in links
            ],
        }

    def create_node(
        self,
        db: Session,
        *,
        user_id: int,
        body: str,
        title: str | None = None,
        category: str = "fact",
        source: str = "manual",
        parent_id: int | None = None,
        canvas_x: float | None = None,
        canvas_y: float | None = None,
    ) -> Memory:
        used_title = (title or _default_title(body)).strip()[:256]
        row = mem_repo.create_memory(
            db,
            memory=body.strip(),
            user_id=user_id,
            category=category,
            source=source,
        )
        row.title = used_title
        row.parent_id = parent_id
        if canvas_x is not None:
            row.canvas_x = canvas_x
        if canvas_y is not None:
            row.canvas_y = canvas_y
        elif parent_id is None:
            count = len(graph_repo.list_nodes(db, user_id=user_id))
            import math

            angle = (2 * math.pi * (count - 1)) / max(count, 1)
            row.canvas_x = 320 + 220 * math.cos(angle)
            row.canvas_y = 280 + 180 * math.sin(angle)
        db.commit()
        db.refresh(row)
        if parent_id is not None:
            graph_repo.set_parent_branch(
                db, node_id=row.id, parent_id=parent_id, user_id=user_id
            )
        self.sync_wiki_links(db, user_id=user_id, node_id=row.id, body=body)
        return row

    def update_node(
        self,
        db: Session,
        *,
        user_id: int,
        node_id: int,
        body: str | None = None,
        title: str | None = None,
        category: str | None = None,
        parent_id: int | None = None,
        canvas_x: float | None = None,
        canvas_y: float | None = None,
        parent_id_set: bool = False,
    ) -> Memory | None:
        row = graph_repo.get_node(db, node_id, user_id=user_id)
        if not row:
            return None
        if body is not None:
            row.memory = body.strip()
        if title is not None:
            row.title = title.strip()[:256]
        if category is not None:
            row.category = category
        if canvas_x is not None:
            row.canvas_x = canvas_x
        if canvas_y is not None:
            row.canvas_y = canvas_y
        if parent_id_set:
            graph_repo.set_parent_branch(
                db, node_id=node_id, parent_id=parent_id, user_id=user_id
            )
        db.commit()
        db.refresh(row)
        if body is not None:
            self.sync_wiki_links(db, user_id=user_id, node_id=node_id, body=body)
        return row

    def delete_node(self, db: Session, *, user_id: int, node_id: int) -> bool:
        row = graph_repo.get_node(db, node_id, user_id=user_id)
        if not row:
            return False
        children = (
            db.query(Memory)
            .filter(Memory.parent_id == node_id, Memory.user_id == user_id)
            .all()
        )
        for child in children:
            child.parent_id = None
        graph_repo.delete_links_for_node(db, node_id)
        mem_repo.delete_memory(db, node_id)
        return True

    def sync_wiki_links(self, db: Session, *, user_id: int, node_id: int, body: str) -> None:
        for target_ref in parse_wiki_targets(body):
            target = self._resolve_target(db, user_id=user_id, ref=target_ref)
            if target and target.id != node_id:
                graph_repo.create_link(
                    db,
                    user_id=user_id,
                    source_id=node_id,
                    target_id=target.id,
                    relation="wiki",
                )

    def _resolve_target(
        self, db: Session, *, user_id: int, ref: str
    ) -> Memory | None:
        if ref.isdigit():
            return graph_repo.get_node(db, int(ref), user_id=user_id)
        return graph_repo.find_by_title(db, user_id=user_id, title=ref)

    def auto_layout(self, db: Session, user_id: int) -> dict:
        import math

        nodes = graph_repo.list_nodes(db, user_id=user_id)
        n = len(nodes)
        for i, node in enumerate(nodes):
            angle = (2 * math.pi * i) / max(n, 1)
            node.canvas_x = 400 + 260 * math.cos(angle)
            node.canvas_y = 320 + 200 * math.sin(angle)
        db.commit()
        return self.get_graph(db, user_id)

    def graph_context_lines(self, db: Session, user_id: int, limit: int = 30) -> list[str]:
        """Ordered context for LLM: roots, then branches, with link hints."""
        nodes = graph_repo.list_nodes(db, user_id=user_id)
        if not nodes:
            return []
        by_id = {n.id: n for n in nodes}
        children: dict[int | None, list[Memory]] = {}
        for n in nodes:
            children.setdefault(n.parent_id, []).append(n)

        lines: list[str] = []

        def walk(parent_id: int | None, depth: int) -> None:
            if len(lines) >= limit:
                return
            for node in children.get(parent_id, []):
                if len(lines) >= limit:
                    return
                indent = "  " * depth
                title = node.title or _default_title(node.memory)
                lines.append(
                    f"{indent}[{node.category}] {title}: {node.memory[:200]}"
                )
                walk(node.id, depth + 1)

        walk(None, 0)
        if len(lines) < limit:
            for node in nodes:
                if len(lines) >= limit:
                    break
                linked = [
                    l.target_id
                    for l in node.outgoing_links
                    if l.relation in ("wiki", "related")
                ]
                for tid in linked[:3]:
                    t = by_id.get(tid)
                    if t:
                        lines.append(
                            f"  → связь: {(t.title or t.memory[:40])}"
                        )
        return lines[:limit]


def _node_dict(n: Memory) -> dict:
    return {
        "id": n.id,
        "title": n.title or _default_title(n.memory),
        "memory": n.memory,
        "category": n.category,
        "source": n.source,
        "parent_id": n.parent_id,
        "canvas_x": n.canvas_x,
        "canvas_y": n.canvas_y,
        "created_at": n.created_at.isoformat() if n.created_at else None,
        "updated_at": n.updated_at.isoformat() if n.updated_at else None,
    }
