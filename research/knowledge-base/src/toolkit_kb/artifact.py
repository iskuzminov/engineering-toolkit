"""Управление артефактами базы знаний: создание, хранение, связи и классификация."""

from __future__ import annotations

import hashlib
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml

from toolkit_kb.errors import KnowledgeBaseError, MetadataError, TaxonomyError, VaultError
from toolkit_kb.metadata import Note, parse_frontmatter, render_note, validate_metadata
from toolkit_kb.storage import (
    DB_FILENAME,
    connect,
    ensure_compatible_schema,
    init_storage,
)
from toolkit_kb.taxonomy import Topic, Taxonomy, load_taxonomy
from toolkit_kb.vault import CONTENT_DIRS, SERVICE_DIR, init_vault

# Коллекции по типам артефактов.
TYPE_COLLECTIONS: dict[str, str] = {
    "link": "Links",
    "tool": "Tools",
    "dev": "Devs",
    "article": "Articles",
    "book": "Books",
    "research": "Researches",
    "note": "Notes",
}

# Шаблоны контента по типам.
CONTENT_TEMPLATES: dict[str, str] = {
    "link": """\
# {title}

{description}

[Источник]({source})
""",
    "tool": """\
# {title}

{description}

**Версия:** {version}  
**Лицензия:** {license}  
**Назначение:** {purpose}  

## Основные возможности
{capabilities}

## Пример использования
{example}

## Связанные материалы
{related_links}

[Источник]({source})
""",
    "dev": """\
# {title}

## Задача
{task}

## Окружение
{environment}

## Решение
{solution}

### Код и конфигурация
```{code_language}
{code}
```

## Проблемы и решения
{problems}

## Связанные материалы
{related_links}

[Источник]({source})
""",
    "article": """\
# {title}

## Резюме
{summary}

## Ключевые тезисы
{theses}

## Цитаты
{quotes}

## Выводы
{conclusions}

[Источник]({source})
""",
}


class ArtifactError(KnowledgeBaseError):
    """Ошибка управления артефактами."""


def _slugify(text: str) -> str:
    """Преобразовать текст в безопасный идентификатор."""
    slug = re.sub(r"[^a-zа-яё0-9]+", "-", text.lower().strip())
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug or "artifact"


def _generate_artifact_id(title: str, source: str) -> str:
    """Сгенерировать уникальный идентификатор артефакта."""
    base = _slugify(title)
    hash_suffix = hashlib.sha256(source.encode("utf-8")).hexdigest()[:8]
    return f"{base}-{hash_suffix}"


def _content_hash(text: str) -> str:
    """Вычислить хэш содержимого для отслеживания изменений."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _iso_today() -> str:
    """Вернуть текущую дату в формате ISO."""
    return date.today().isoformat()


def _now_iso() -> str:
    """Вернуть текущую дату и время в формате ISO."""
    return datetime.now().isoformat()


def _read_vault_note(vault_path: Path, rel_path: str) -> tuple[dict[str, Any], str] | None:
    """Прочитать заметку из Vault по относительному пути."""
    file_path = vault_path / rel_path
    if not file_path.is_file():
        return None
    text = file_path.read_text(encoding="utf-8")
    try:
        metadata, body = parse_frontmatter(text)
        return metadata, body
    except MetadataError:
        return None


def _find_related_artifacts(
    vault_path: Path,
    topics: list[str],
    exclude_id: str,
    limit: int = 5,
) -> list[tuple[str, str, str]]:
    """Найти связанные артефакты в Vault по пересекающимся темам.

    Возвращает список кортежей (id, title, relative_path).
    """
    related: list[tuple[str, str, str]] = []
    seen_ids: set[str] = set()

    for collection in CONTENT_DIRS:
        collection_dir = vault_path / collection
        if not collection_dir.is_dir():
            continue
        for md_file in sorted(collection_dir.rglob("*.md")):
            try:
                text = md_file.read_text(encoding="utf-8")
                metadata, _body = parse_frontmatter(text)
            except (MetadataError, OSError):
                continue
            artifact_id = metadata.get("id")
            if not artifact_id or artifact_id == exclude_id or artifact_id in seen_ids:
                continue
            artifact_tags = metadata.get("tags", [])
            if not isinstance(artifact_tags, list):
                continue
            if any(tag in topics for tag in artifact_tags):
                seen_ids.add(artifact_id)
                rel_path = md_file.relative_to(vault_path).as_posix()
                related.append((artifact_id, str(metadata.get("title", "")), rel_path))
                if len(related) >= limit:
                    return related
    return related


def _wiki_links(related: list[tuple[str, str, str]]) -> str:
    """Сформировать блок вики-ссылок на связанные артефакты."""
    if not related:
        return ""
    lines = ["## Связанные материалы"]
    for _artifact_id, title, _rel_path in related:
        display = title or _artifact_id
        lines.append(f"- [[{display}]]")
    return "\n".join(lines)


def create_artifact(
    vault_path: Path,
    db_path: Path,
    *,
    source: str,
    title: str,
    description: str,
    artifact_type: str,
    topics: list[str],
    language: str = "ru",
    status: str = "proposed",
    version: str | None = None,
    license_: str | None = None,
    purpose: str | None = None,
    capabilities: str | None = None,
    example: str | None = None,
    task: str | None = None,
    environment: str | None = None,
    solution: str | None = None,
    code: str | None = None,
    code_language: str = "",
    problems: str | None = None,
    summary: str | None = None,
    theses: str | None = None,
    quotes: str | None = None,
    conclusions: str | None = None,
    created: str | None = None,
    updated: str | None = None,
    auto_link: bool = True,
) -> dict[str, Any]:
    """Создать артефакт в Vault и SQLite.

    Параметры по типам:
    - link: description, source
    - tool: description, version, license_, purpose, capabilities, example, source
    - dev: task, environment, solution, code, code_language, problems, source
    - article: summary, theses, quotes, conclusions, source
    """
    today = _iso_today()
    created_date = created or today
    updated_date = updated or today
    artifact_id = _generate_artifact_id(title, source)

    if artifact_type not in TYPE_COLLECTIONS:
        raise ArtifactError(f"Неподдерживаемый тип артефакта: {artifact_type}")

    collection = TYPE_COLLECTIONS[artifact_type]

    # Формируем тело заметки по шаблону типа.
    template = CONTENT_TEMPLATES.get(artifact_type, "{body}")
    body = template.format(
        title=title,
        description=description or "",
        source=source,
        version=version or "",
        license=license_ or "",
        purpose=purpose or "",
        capabilities=capabilities or "",
        example=example or "",
        task=task or "",
        environment=environment or "",
        solution=solution or "",
        code=code or "",
        code_language=code_language or "",
        problems=problems or "",
        summary=summary or "",
        theses=theses or "",
        quotes=quotes or "",
        conclusions=conclusions or "",
        related_links="",
        body="",
    ).strip()

    # Добавляем вики-ссылки на связанные артефакты.
    if auto_link and topics:
        related = _find_related_artifacts(vault_path, topics, artifact_id)
        links_block = _wiki_links(related)
        if links_block:
            body = f"{body}\n\n{links_block}"

    # Frontmatter.
    metadata: dict[str, Any] = {
        "id": artifact_id,
        "type": artifact_type,
        "title": title,
        "source": source,
        "created": created_date,
        "updated": updated_date,
        "tags": topics,
        "language": language,
        "status": status,
    }
    if version is not None:
        metadata["version"] = version
    if license_ is not None:
        metadata["license"] = license_

    note_text = render_note(metadata, body)

    # Пишем файл в Vault.
    vault_path = Path(vault_path).expanduser().resolve()
    file_rel = f"{collection}/{artifact_id}.md"
    file_path = vault_path / file_rel
    if file_path.exists():
        raise ArtifactError(f"Артефакт уже существует: {file_rel}")
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(note_text, encoding="utf-8")

    # Пишем в SQLite.
    content_hash = _content_hash(note_text)
    connection = connect(db_path)
    try:
        connection.execute(
            """
            INSERT INTO artifacts (id, type, title, url, created, updated, content_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (artifact_id, artifact_type, title, source, created_date, updated_date, content_hash),
        )
        now = _now_iso()
        for topic in topics:
            connection.execute(
                """
                INSERT INTO artifact_topics (artifact_id, topic_id, relevance, method, review_status, assigned_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (artifact_id, topic, 1.0, "automatic", status, now),
            )
            connection.execute(
                """
                INSERT INTO interest_signals (id, artifact_id, kind, occurred_at)
                VALUES (?, ?, ?, ?)
                """,
                (f"{artifact_id}-{topic}-created", artifact_id, "created", now),
            )
        connection.commit()
    finally:
        connection.close()

    return {
        "id": artifact_id,
        "type": artifact_type,
        "title": title,
        "collection": collection,
        "file": file_rel,
        "topics": topics,
    }


def get_artifact(vault_path: Path, db_path: Path, artifact_id: str) -> dict[str, Any] | None:
    """Прочитать артефакт из Vault и SQLite по идентификатору."""
    vault_path = Path(vault_path).expanduser().resolve()

    # Ищем файл по всем коллекциям.
    for collection in CONTENT_DIRS:
        file_path = vault_path / collection / f"{artifact_id}.md"
        if file_path.is_file():
            text = file_path.read_text(encoding="utf-8")
            metadata, body = parse_frontmatter(text)
            validate_metadata(metadata)
            return {
                "id": metadata["id"],
                "type": metadata["type"],
                "title": metadata["title"],
                "source": metadata.get("source", ""),
                "created": metadata.get("created", ""),
                "updated": metadata.get("updated", ""),
                "tags": metadata.get("tags", []),
                "language": metadata.get("language", ""),
                "status": metadata.get("status", ""),
                "body": body,
                "file": f"{collection}/{artifact_id}.md",
            }

    # Если не нашли в файлах — пробуем из SQLite.
    connection = connect(db_path)
    try:
        row = connection.execute(
            "SELECT id, type, title, url, created, updated, content_hash FROM artifacts WHERE id = ?",
            (artifact_id,),
        ).fetchone()
        if row is None:
            return None
        return {
            "id": row["id"],
            "type": row["type"],
            "title": row["title"],
            "source": row["url"],
            "created": row["created"],
            "updated": row["updated"],
            "tags": [],
            "body": "",
            "file": "",
        }
    finally:
        connection.close()


def search_artifacts(
    vault_path: Path,
    db_path: Path,
    *,
    topics: list[str] | None = None,
    tags: list[str] | None = None,
    artifact_type: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Поиск артефактов по темам, тегам и типу."""
    vault_path = Path(vault_path).expanduser().resolve()
    results: list[dict[str, Any]] = []

    for collection in CONTENT_DIRS:
        collection_dir = vault_path / collection
        if not collection_dir.is_dir():
            continue
        for md_file in sorted(collection_dir.rglob("*.md")):
            try:
                text = md_file.read_text(encoding="utf-8")
                metadata, _body = parse_frontmatter(text)
            except (MetadataError, OSError):
                continue

            if artifact_type and metadata.get("type") != artifact_type:
                continue

            artifact_tags = metadata.get("tags", [])
            if not isinstance(artifact_tags, list):
                artifact_tags = []

            match_topics = not topics or any(t in artifact_tags for t in topics)
            match_tags = not tags or any(t in artifact_tags for t in tags)
            if not (match_topics and match_tags):
                continue

            results.append(
                {
                    "id": metadata.get("id", ""),
                    "type": metadata.get("type", ""),
                    "title": metadata.get("title", ""),
                    "source": metadata.get("source", ""),
                    "tags": artifact_tags,
                    "file": f"{collection}/{md_file.stem}.md",
                }
            )
            if len(results) >= limit:
                return results

    return results


def ensure_taxonomy_topics(
    taxonomy_path: Path,
    new_topics: list[tuple[str, str]],
) -> list[tuple[str, str]]:
    """Проверить темы в таксономии и вернуть список новых для добавления.

    new_topics: список (id_english, name_russian).
    Возвращает темы, которых ещё нет в таксономии.
    """
    taxonomy = load_taxonomy(taxonomy_path)
    existing_ids = {t.id for t in taxonomy.topics}
    existing_names = {t.name for t in taxonomy.topics}

    missing: list[tuple[str, str]] = []
    for topic_id, topic_name in new_topics:
        if topic_id not in existing_ids and topic_name not in existing_names:
            missing.append((topic_id, topic_name))
    return missing


def append_taxonomy_topics(
    taxonomy_path: Path,
    new_topics: list[tuple[str, str]],
) -> None:
    """Добавить новые темы в таксономию со статусом candidate."""
    taxonomy_path = Path(taxonomy_path)
    text = taxonomy_path.read_text(encoding="utf-8")
    data = yaml.safe_load(text)

    if not isinstance(data, dict) or "topics" not in data:
        raise TaxonomyError("Неверная структура таксономии для добавления тем.")

    existing_ids = {t["id"] for t in data["topics"] if isinstance(t, dict)}

    for topic_id, topic_name in new_topics:
        if topic_id in existing_ids:
            continue
        data["topics"].append(
            {
                "id": topic_id,
                "name": topic_name,
                "parent_id": None,
                "status": "candidate",
                "description": "",
                "aliases": [],
            }
        )
        existing_ids.add(topic_id)

    taxonomy_path.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False, default_flow_style=False),
        encoding="utf-8",
    )
