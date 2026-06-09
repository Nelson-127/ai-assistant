from app.prompts.lewis_system import (
    LEWIS_IDENTITY,
    LEWIS_WELCOME_RU,
    normalize_brand_names,
)


def test_identity_keeps_latin_names():
    assert "Lewis" in LEWIS_IDENTITY
    assert "Never translate" in LEWIS_IDENTITY
    assert "second brain" in LEWIS_IDENTITY


def test_welcome_uses_latin_lewis_not_cyrillic():
    assert "Lewis" in LEWIS_WELCOME_RU
    assert "Льюис" not in LEWIS_WELCOME_RU
    assert "Nelson" in LEWIS_WELCOME_RU


def test_normalize_brand_names():
    assert normalize_brand_names("Я Льюис, создан Нельсоном.") == (
        "Я Lewis, создан Nelsonом."
    )
