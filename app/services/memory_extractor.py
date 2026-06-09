import json
import logging
import re

from sqlalchemy.orm import Session

from app.core.config import DEFAULT_MODEL, MEMORY_EXTRACT_ENABLED
from app.domain.enums import MemoryCategory, MemorySource
from app.prompts.lewis_system import MEMORY_EXTRACT_PROMPT
from app.services.memory_service import MemoryService
from app.services.ollama_client import chat_completion
from database.database import SessionLocal

logger = logging.getLogger(__name__)


def try_extract_memories(
    user_id: int,
    user_message: str,
    assistant_message: str,
) -> None:
    if not MEMORY_EXTRACT_ENABLED or user_id is None:
        return
    if len(user_message.strip()) < 20:
        return

    prompt = MEMORY_EXTRACT_PROMPT.format(
        user_message=user_message[:4000],
        assistant_message=assistant_message[:4000],
    )
    try:
        response = chat_completion(
            [{"role": "user", "content": prompt}],
            model=DEFAULT_MODEL,
            stream=False,
        )
        raw = response["message"]["content"].strip()
        facts = _parse_facts_json(raw)
    except Exception as exc:
        logger.warning("Memory extraction failed: %s", exc)
        return

    if not facts:
        return

    db = SessionLocal()
    try:
        service = MemoryService()
        for fact in facts[:5]:
            if len(fact) < 3 or len(fact) > 2000:
                continue
            service.create(
                db,
                user_id=user_id,
                text=fact,
                category=MemoryCategory.FACT,
                source=MemorySource.CHAT,
            )
    finally:
        db.close()


def _parse_facts_json(raw: str) -> list[str]:
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    if not match:
        return []
    try:
        data = json.loads(match.group())
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []
    return [str(item).strip() for item in data if isinstance(item, str) and item.strip()]
