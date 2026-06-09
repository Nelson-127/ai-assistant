from collections.abc import Iterator

from ollama import chat

from app.core.config import DEFAULT_MODEL


class OllamaUnavailableError(Exception):
    pass


def chat_completion(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    stream: bool = False,
):
    used_model = model or DEFAULT_MODEL
    try:
        return chat(model=used_model, messages=messages, stream=stream)
    except Exception as exc:
        raise OllamaUnavailableError(
            "Ollama недоступна. Запустите: ollama serve && ollama pull "
            f"{used_model}"
        ) from exc


def collect_stream(chunks: Iterator) -> str:
    parts: list[str] = []
    for chunk in chunks:
        content = chunk.get("message", {}).get("content")
        if content:
            parts.append(content)
    return "".join(parts)
