from collections.abc import Iterator

from sqlalchemy.orm import Session

from app.core.config import CHAT_HISTORY_LIMIT, DEFAULT_MODEL
from app.prompts.lewis_system import (
    LEWIS_IDENTITY,
    build_memory_context,
    normalize_brand_names,
)

from app.services.memory_service import MemoryService
from app.services.model_router import resolve_model
from app.services.ollama_client import (
    OllamaUnavailableError,
    chat_completion,
    collect_stream,
)

from database.repositories import conversation_repository as conv_repo


class LewisChatService:
    def __init__(self) -> None:
        self._memory = MemoryService()

    def build_messages(
        self,
        db: Session,
        *,
        user_id: int | None,
        prompt: str,

    ) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = [
            {"role": "system", "content": LEWIS_IDENTITY},
        ]

        if user_id is not None:
            lines = self._memory.memory_lines(db, user_id)
            messages.append(
                {
                    "role": "system",
                    "content": build_memory_context(lines),
                }
            )

        if user_id is not None:
            history = conv_repo.get_last_conversations(
                db, CHAT_HISTORY_LIMIT, user_id=user_id
            )
            for conversation in history:
                messages.append(
                    {"role": "user", "content": conversation.user_message}
                )
                messages.append(
                    {
                        "role": "assistant",
                        "content": conversation.assistant_message,
                    }
                )

        messages.append({"role": "user", "content": prompt})
        return messages

    def chat(
        self,
        db: Session,
        *,
        user_id: int | None,
        message: str,
        model: str | None = None,
    ) -> dict[str, str]:
        used_model = resolve_model(message, model)
        messages = self.build_messages(db, user_id=user_id, prompt=message)
        response = chat_completion(messages, model=used_model, stream=False)
        answer = normalize_brand_names(response["message"]["content"])
        return {
            "answer": answer,
            "model": used_model,
        }

    def chat_stream(
        self,
        db: Session,
        *,
        user_id: int | None,
        message: str,
        model: str | None = None,
    ) -> tuple[str, Iterator]:
        used_model = resolve_model(message, model)
        messages = self.build_messages(db, user_id=user_id, prompt=message)
        stream = chat_completion(messages, model=used_model, stream=True)
        return used_model, stream

    def persist_exchange(
        self,
        db: Session,
        *,
        user_id: int | None,
        user_message: str,
        assistant_message: str,
        model: str,
    ):
        return conv_repo.save_conversation(
            db,
            user_message=user_message,
            assistant_message=normalize_brand_names(assistant_message),
            user_id=user_id,
            model=model,
        )

    @staticmethod
    def stream_to_answer(stream: Iterator) -> str:
        return normalize_brand_names(collect_stream(stream))
