from datetime import datetime

from pydantic import BaseModel, Field


class StatsOut(BaseModel):
    users: int
    active_users: int
    chat_rooms: int
    chat_messages: int
    ai_conversations: int
    memories: int
    api_keys: int


class UserAdminOut(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UpdateUserRequest(BaseModel):
    role: str | None = None
    is_active: bool | None = None
    display_name: str | None = None


class MemoryOut(BaseModel):
    id: int
    memory: str
    category: str
    source: str
    user_id: int | None
    created_at: datetime
    updated_at: datetime | None = None

    class Config:
        from_attributes = True


class MemoryCreateRequest(BaseModel):
    memory: str = Field(min_length=1)
    user_id: int = Field(description="ID пользователя, которому принадлежит факт")
    category: str = Field(default="fact", max_length=32)


class ConversationOut(BaseModel):
    id: int
    user_id: int | None
    user_message: str
    assistant_message: str
    model: str
    created_at: datetime

    class Config:
        from_attributes = True


class ApiKeyOut(BaseModel):
    id: int
    name: str
    key_prefix: str
    scopes: str
    is_active: bool
    user_id: int
    username: str
    last_used_at: datetime | None
    created_at: datetime


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    scopes: str = "chat,ai"


class ApiKeyCreateResponse(BaseModel):
    id: int
    name: str
    key: str
    key_prefix: str
    scopes: str
