from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.schemas.memory_graph import (
    GraphEdgeOut,
    GraphLinkCreate,
    GraphNodeCreate,
    GraphNodeOut,
    GraphNodeUpdate,
    MemoryGraphOut,
)
from app.services.memory_graph_service import MemoryGraphService
from database.repositories import memory_graph_repository as graph_repo

router = APIRouter(prefix="/api/ai/graph", tags=["memory-graph"])

_graph = MemoryGraphService()


def _graph_response(db: Session, user_id: int) -> MemoryGraphOut:
    nodes = graph_repo.list_nodes(db, user_id=user_id)
    links = graph_repo.list_links(db, user_id=user_id)
    return MemoryGraphOut(
        nodes=[GraphNodeOut.model_validate(n) for n in nodes],
        edges=[
            GraphEdgeOut(
                id=link.id,
                source=link.source_id,
                target=link.target_id,
                relation=link.relation,
            )
            for link in links
        ],
    )


@router.get("", response_model=MemoryGraphOut)
def get_graph(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return _graph_response(db, user.id)


@router.post("/layout", response_model=MemoryGraphOut)
def layout_graph(user=Depends(get_current_user), db: Session = Depends(get_db)):
    _graph.auto_layout(db, user.id)
    return _graph_response(db, user.id)


@router.post("/nodes", response_model=GraphNodeOut)
def create_node(
    body: GraphNodeCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = _graph.create_node(
        db,
        user_id=user.id,
        body=body.memory,
        title=body.title,
        category=body.category,
        parent_id=body.parent_id,
        canvas_x=body.canvas_x,
        canvas_y=body.canvas_y,
    )
    return GraphNodeOut.model_validate(row)


@router.patch("/nodes/{node_id}", response_model=GraphNodeOut)
def update_node(
    node_id: int,
    body: GraphNodeUpdate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fields = body.model_dump(exclude_unset=True)
    row = _graph.update_node(
        db,
        user_id=user.id,
        node_id=node_id,
        body=body.memory,
        title=body.title,
        category=body.category,
        parent_id=body.parent_id,
        canvas_x=body.canvas_x,
        canvas_y=body.canvas_y,
        parent_id_set="parent_id" in fields,
    )
    if not row:
        raise HTTPException(404, detail="Заметка не найдена")
    return GraphNodeOut.model_validate(row)


@router.delete("/nodes/{node_id}")
def delete_node(
    node_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not _graph.delete_node(db, user_id=user.id, node_id=node_id):
        raise HTTPException(404, detail="Заметка не найдена")
    return {"ok": True}


@router.post("/links")
def create_link(
    body: GraphLinkCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not graph_repo.get_node(db, body.source_id, user_id=user.id):
        raise HTTPException(404, detail="Источник не найден")
    if not graph_repo.get_node(db, body.target_id, user_id=user.id):
        raise HTTPException(404, detail="Цель не найдена")
    link = graph_repo.create_link(
        db,
        user_id=user.id,
        source_id=body.source_id,
        target_id=body.target_id,
        relation=body.relation,
    )
    if not link:
        raise HTTPException(400, detail="Нельзя связать заметку с собой")
    return {"id": link.id, "source": link.source_id, "target": link.target_id, "relation": link.relation}


@router.delete("/links/{link_id}")
def delete_link(
    link_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not graph_repo.delete_link(db, link_id, user_id=user.id):
        raise HTTPException(404, detail="Связь не найдена")
    return {"ok": True}
