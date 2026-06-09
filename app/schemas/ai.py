from datetime import datetime

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=16000)
    model: str | None = Field(
        default=None,
        description="qwen3:4b, qwen3:8b, or auto for automatic routing",
    )


class ChatResponse(BaseModel):
    answer: str
    model: str


class ConversationOut(BaseModel):
    id: int
    user_message: str
    assistant_message: str
    model: str
    created_at: datetime

    class Config:
        from_attributes = True


class MemoryOut(BaseModel):
    id: int
    title: str | None = None
    memory: str
    category: str
    source: str
    user_id: int | None
    parent_id: int | None = None
    canvas_x: float = 0.0
    canvas_y: float = 0.0
    created_at: datetime
    updated_at: datetime | None = None

    class Config:
        from_attributes = True


class MemoryCreateRequest(BaseModel):
    memory: str = Field(min_length=1, max_length=4000)
    title: str | None = Field(default=None, max_length=256)
    category: str = Field(default="fact", max_length=32)
    parent_id: int | None = None


class MemoryUpdateRequest(BaseModel):
    memory: str = Field(min_length=1, max_length=4000)
    title: str | None = Field(default=None, max_length=256)
    category: str | None = Field(default=None, max_length=32)
    parent_id: int | None = None
