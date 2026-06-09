from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.auth import UserPublic


class CreateDirectChatRequest(BaseModel):
    username: str


class CreateGroupRequest(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    usernames: list[str] = Field(min_length=1)


class SendMessageRequest(BaseModel):
    body: str = Field(min_length=1, max_length=8000)


class MessageOut(BaseModel):
    id: int
    room_id: int
    body: str
    sender: UserPublic
    created_at: datetime

    class Config:
        from_attributes = True


class RoomOut(BaseModel):
    id: int
    name: str | None
    is_group: bool
    members: list[UserPublic]
    last_message: str | None = None
    last_message_at: datetime | None = None
    unread_count: int = 0

    class Config:
        from_attributes = True
