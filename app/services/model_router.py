from app.core.config import (
    DEFAULT_MODEL,
    HEAVY_KEYWORDS,
    HEAVY_MIN_MESSAGE_LENGTH,
    HEAVY_MODEL,
)


def resolve_model(message: str, requested: str | None = None) -> str:
    if requested and requested not in ("auto", ""):
        return requested

    text = message.strip()
    lower = text.lower()

    if len(text) >= HEAVY_MIN_MESSAGE_LENGTH:
        return HEAVY_MODEL

    if "```" in text:
        return HEAVY_MODEL

    for keyword in HEAVY_KEYWORDS:
        if keyword in lower:
            return HEAVY_MODEL

    return DEFAULT_MODEL
