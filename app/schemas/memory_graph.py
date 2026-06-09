from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class GraphNodeOut(BaseModel):
    id: int
    title: str | None = None
    memory: str
    category: str
    source: str
    parent_id: int | None = None
    canvas_x: float = 0.0
    canvas_y: float = 0.0
    created_at: datetime | None = None
    updated_at: datetime | None = None

    class Config:
        from_attributes = True

    @model_validator(mode="after")
    def fill_title(self) -> "GraphNodeOut":
        if not self.title:
            line = (self.memory or "").strip().split("\n", 1)[0]
            self.title = (line[:77] + "...") if len(line) > 80 else (line or "Заметка")
        return self


class GraphEdgeOut(BaseModel):
    id: int
    source: int
    target: int
    relation: str


class MemoryGraphOut(BaseModel):
    nodes: list[GraphNodeOut]
    edges: list[GraphEdgeOut]


class GraphNodeCreate(BaseModel):
    memory: str = Field(min_length=1, max_length=8000)
    title: str | None = Field(default=None, max_length=256)
    category: str = Field(default="fact", max_length=32)
    parent_id: int | None = None
    canvas_x: float | None = None
    canvas_y: float | None = None


class GraphNodeUpdate(BaseModel):
    memory: str | None = Field(default=None, min_length=1, max_length=8000)
    title: str | None = Field(default=None, max_length=256)
    category: str | None = Field(default=None, max_length=32)
    parent_id: int | None = None
    canvas_x: float | None = None
    canvas_y: float | None = None


class GraphLinkCreate(BaseModel):
    source_id: int
    target_id: int
    relation: str = Field(default="related", max_length=32)
