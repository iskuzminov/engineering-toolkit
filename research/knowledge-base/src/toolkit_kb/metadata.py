"""Метаданные заметок базы знаний: разбор, проверка и формирование YAML frontmatter."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import yaml

from toolkit_kb.errors import MetadataError

REQUIRED_FIELDS = ("id", "type", "title", "created", "updated", "tags")
OPTIONAL_STRING_FIELDS = ("source", "language", "kind", "status")


@dataclass
class Note:
    """Markdown-заметка базы знаний."""

    metadata: dict[str, Any]
    body: str


def validate_metadata(metadata: dict[str, Any]) -> None:
    """Проверить минимальный контракт YAML frontmatter.

    Типы артефактов расширяемые, поэтому дополнительные поля не запрещаются.
    """
    if not isinstance(metadata, dict):
        raise MetadataError("Frontmatter должен быть YAML-объектом.")

    for field in REQUIRED_FIELDS:
        if field not in metadata:
            raise MetadataError(f"В frontmatter отсутствует обязательное поле: {field}")

    for field in ("id", "type", "title"):
        value = metadata[field]
        if not isinstance(value, str) or not value.strip():
            raise MetadataError(f"Поле {field} должно быть непустой строкой.")

    for field in ("created", "updated"):
        value = metadata[field]
        if not _is_iso_date(value):
            raise MetadataError(f"Поле {field} должно быть датой ISO (YYYY-MM-DD).")

    tags = metadata["tags"]
    if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
        raise MetadataError("Поле tags должно быть списком строк.")

    for field in OPTIONAL_STRING_FIELDS:
        if field in metadata and metadata[field] is not None and not isinstance(metadata[field], str):
            raise MetadataError(f"Поле {field} должно быть строкой или пустым значением.")

    if "authors" in metadata and metadata["authors"] is not None:
        authors = metadata["authors"]
        if not isinstance(authors, list) or any(not isinstance(author, str) for author in authors):
            raise MetadataError("Поле authors должно быть списком строк.")


def _is_iso_date(value: Any) -> bool:
    """Проверить дату в формате ISO; YAML может вернуть date/datetime."""
    if isinstance(value, datetime):
        return True
    if isinstance(value, date):
        return True
    if not isinstance(value, str):
        return False
    try:
        if len(value) == 10:
            date.fromisoformat(value)
        else:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Разделить Markdown на YAML frontmatter и тело."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n")
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise MetadataError("Заметка должна начинаться с YAML frontmatter (---).")

    try:
        end = next(index for index in range(1, len(lines)) if lines[index].strip() == "---")
    except StopIteration as exc:
        raise MetadataError("Не закрыт блок YAML frontmatter (---).") from exc

    yaml_text = "\n".join(lines[1:end])
    try:
        metadata = yaml.safe_load(yaml_text)
    except yaml.YAMLError as exc:
        raise MetadataError(f"Не удалось разобрать YAML frontmatter: {exc}") from exc

    if metadata is None:
        metadata = {}
    if not isinstance(metadata, dict):
        raise MetadataError("Frontmatter должен быть YAML-объектом.")

    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return metadata, body


def parse_note(text: str) -> Note:
    """Разобрать и проверить заметку."""
    metadata, body = parse_frontmatter(text)
    validate_metadata(metadata)
    return Note(metadata=metadata, body=body)


def validate_note(note: Note) -> None:
    """Проверить метаданные заметки."""
    validate_metadata(note.metadata)


def render_note(metadata: dict[str, Any], body: str) -> str:
    """Сформировать заметку из метаданных и свободного тела."""
    validate_metadata(metadata)
    yaml_text = yaml.safe_dump(
        metadata,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
    ).strip()
    header = f"---\n{yaml_text}\n---\n"
    body_text = body.lstrip("\n").rstrip("\n")
    if not body_text:
        return header
    return f"{header}\n{body_text}\n"
