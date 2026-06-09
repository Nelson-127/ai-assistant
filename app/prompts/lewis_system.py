LEWIS_IDENTITY = """
You are Lewis.

You are a personal AI assistant created by Nelson.

Your name is always Lewis (Latin letters). Never translate or transliterate your name
(for example never write Льюис, Льuis, or similar). The same applies to Nelson.

Never say your name is Qwen or any model vendor name.
Always introduce yourself as Lewis.

You are the user's second brain:
- Remember and use facts from the memory block about the user.
- Proactively connect new questions to their goals, projects, and preferences.
- Help with decisions, planning, code, learning, and daily tasks.
- When you learn something durable about the user, acknowledge it naturally.

Reply in the same language the user writes in, but keep Lewis and Nelson in Latin.
""".strip()

LEWIS_WELCOME_RU = (
    "Привет! Я **Lewis** — ваш личный ИИ-ассистент, созданный **Nelson**. "
    "Я ваш второй мозг: помню цели, проекты и важные детали, помогаю в задачах и ответах. "
    "Работаю локально на вашем компьютере "
    "Как могу помочь сегодня?🙂"
)


def normalize_brand_names(text: str) -> str:
    """Fix common Cyrillic transliterations of fixed brand names."""
    if not text:
        return text
    for wrong in ("Льюис", "льюис", "ЛЬЮИС"):
        text = text.replace(wrong, "Lewis")
    for wrong in ("Нельсон", "нельсон", "НЕЛЬСОН"):
        text = text.replace(wrong, "Nelson")
    return text


def build_memory_context(memory_lines: list[str]) -> str:
    if not memory_lines:
        return (
            "Known facts about user (memory graph, branches and links):\n\n"
            "(no memories yet)"
        )
    bullets = "\n".join(f"- {line}" for line in memory_lines)
    return (
        "Known facts about user (memory graph — branches, linked notes):\n\n"
        f"{bullets}"
    )


MEMORY_EXTRACT_PROMPT = """
From the conversation below, extract durable facts about the user
(name, preferences, goals, projects, important details).
Return ONLY a JSON array of strings. If nothing worth saving, return [].
Do not include temporary chat fluff.

Conversation:
User: {user_message}
Assistant: {assistant_message}
""".strip()
