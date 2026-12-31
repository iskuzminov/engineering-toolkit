"""Шаблоны заметок базы знаний."""

from __future__ import annotations

from pathlib import Path

from toolkit_kb.errors import MetadataError
from toolkit_kb.metadata import REQUIRED_FIELDS, parse_frontmatter

RESOURCES_DIR = Path(__file__).resolve().parent / "resources"
TEMPLATES_DIR = RESOURCES_DIR / "templates"
NOTE_TYPES = ("article", "book", "link", "tool", "dev", "research", "note")


def template_path(note_type: str) -> Path:
    """Вернуть путь к шаблону типа заметки."""
    return TEMPLATES_DIR / f"{note_type}.md"


def load_template(note_type: str) -> str:
    """Загрузить текст шаблона типа заметки."""
    path = template_path(note_type)
    if not path.is_file():
        raise MetadataError(f"Шаблон заметки не найден: {note_type}")
    return path.read_text(encoding="utf-8")


def validate_template(note_type: str, text: str | None = None) -> None:
    """Проверить, что заголовок шаблона соответствует базовому контракту."""
    content = text if text is not None else load_template(note_type)
    metadata, body = parse_frontmatter(content)
    for field in REQUIRED_FIELDS:
        if field not in metadata:
            raise MetadataError(f"В шаблоне {note_type} отсутствует поле: {field}")
    if metadata.get("type") != note_type:
        raise MetadataError(f"В шаблоне {note_type} поле type должно быть равно {note_type}.")
    if not body.lstrip().startswith("# "):
        raise MetadataError(f"В шаблоне {note_type} отсутствует заголовок H1.")
