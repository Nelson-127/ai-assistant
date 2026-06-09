from app.services.model_router import resolve_model
from app.core.config import DEFAULT_MODEL, HEAVY_MODEL


def test_model_router_default():
    assert resolve_model("Привет, как дела?") == DEFAULT_MODEL


def test_model_router_heavy_keyword():
    assert resolve_model("Помоги спроектировать architecture сервиса") == HEAVY_MODEL


def test_model_router_explicit():
    assert resolve_model("hi", "qwen3:8b") == "qwen3:8b"


def test_model_router_auto():
    assert resolve_model("short", "auto") == DEFAULT_MODEL
