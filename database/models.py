from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    display_name = Column(String(128), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(16), default="user", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    api_keys = relationship("ApiKey", back_populates="user")
    sent_messages = relationship("ChatMessage", back_populates="sender")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    user_message = Column(Text, nullable=False)
    assistant_message = Column(Text, nullable=False)
    model = Column(String(64), default="qwen3:4b")
    created_at = Column(DateTime, server_default=func.now())


class Memory(Base):
    __tablename__ = "memories"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    title = Column(String(256), nullable=True)
    memory = Column(Text, nullable=False)
    category = Column(String(32), default="fact", nullable=False)
    source = Column(String(32), default="manual", nullable=False)
    parent_id = Column(Integer, ForeignKey("memories.id", ondelete="SET NULL"), nullable=True)
    canvas_x = Column(Float, default=0.0, nullable=False)
    canvas_y = Column(Float, default=0.0, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    parent = relationship("Memory", remote_side=[id], backref="children")
    outgoing_links = relationship(
        "MemoryLink",
        foreign_keys="MemoryLink.source_id",
        back_populates="source",
        cascade="all, delete-orphan",
    )
    incoming_links = relationship(
        "MemoryLink",
        foreign_keys="MemoryLink.target_id",
        back_populates="target",
        cascade="all, delete-orphan",
    )


class MemoryLink(Base):
    __tablename__ = "memory_links"
    __table_args__ = (
        UniqueConstraint("source_id", "target_id", "relation", name="uq_memory_link"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    source_id = Column(
        Integer, ForeignKey("memories.id", ondelete="CASCADE"), nullable=False
    )
    target_id = Column(
        Integer, ForeignKey("memories.id", ondelete="CASCADE"), nullable=False
    )
    relation = Column(String(32), default="related", nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    source = relationship("Memory", foreign_keys=[source_id], back_populates="outgoing_links")
    target = relationship("Memory", foreign_keys=[target_id], back_populates="incoming_links")


class ChatRoom(Base):
    __tablename__ = "chat_rooms"

    id = Column(Integer, primary_key=True)
    name = Column(String(128), nullable=True)
    is_group = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    members = relationship("ChatMember", back_populates="room")
    messages = relationship("ChatMessage", back_populates="room")


class ChatMember(Base):
    __tablename__ = "chat_members"
    __table_args__ = (UniqueConstraint("room_id", "user_id", name="uq_room_user"),)

    id = Column(Integer, primary_key=True)
    room_id = Column(Integer, ForeignKey("chat_rooms.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    joined_at = Column(DateTime, server_default=func.now())

    room = relationship("ChatRoom", back_populates="members")
    user = relationship("User")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True)
    room_id = Column(Integer, ForeignKey("chat_rooms.id"), nullable=False, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    room = relationship("ChatRoom", back_populates="messages")
    sender = relationship("User", back_populates="sent_messages")


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(128), nullable=False)
    key_prefix = Column(String(16), nullable=False, index=True)
    key_hash = Column(String(255), nullable=False)
    scopes = Column(String(255), default="chat,ai", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="api_keys")
