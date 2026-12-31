"""Эволюционная таксономия тем базы знаний."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from toolkit_kb.errors import TaxonomyError

TAXONOMY_FILENAME = "taxonomy.yaml"
RESOURCES_DIR = Path(__file__).resolve().parent / "resources"
BUILTIN_TAXONOMY_PATH = RESOURCES_DIR / "taxonomy" / "Таксономия.yaml"
VALID_STATUSES = ("candidate", "active")


@dataclass
class Topic:
    """Тема таксономии."""

    id: str
    name: str
    parent_id: str | None = None
    status: str = "candidate"
    description: str = ""
    aliases: list[str] = field(default_factory=list)


@dataclass
class Taxonomy:
    """Загруженная таксономия."""

    version: int
    topics: list[Topic]

    def by_id(self) -> dict[str, Topic]:
        """Вернуть темы по их идентификаторам."""
        return {topic.id: topic for topic in self.topics}


def load_taxonomy(path: Path | None = None) -> Taxonomy:
    """Загрузить и проверить таксономию из YAML."""
    source = path or BUILTIN_TAXONOMY_PATH
    try:
        data = yaml.safe_load(source.read_text(encoding="utf-8"))
    except OSError as exc:
        raise TaxonomyError(f"Не удалось прочитать таксономию: {source}") from exc
    except yaml.YAMLError as exc:
        raise TaxonomyError(f"Не удалось разобрать YAML таксономии: {source}") from exc

    if not isinstance(data, dict):
        raise TaxonomyError("Файл таксономии должен быть YAML-объектом.")

    version = data.get("version")
    if not isinstance(version, int) or version < 1:
        raise TaxonomyError("Версия таксономии должна быть положительным целым числом.")

    raw_topics = data.get("topics")
    if not isinstance(raw_topics, list):
        raise TaxonomyError("Список topics таксономии отсутствует или имеет неверный тип.")

    topics: list[Topic] = []
    seen: set[str] = set()
    for raw in raw_topics:
        if not isinstance(raw, dict):
            raise TaxonomyError("Каждая тема таксономии должна быть YAML-объектом.")
        topic = _parse_topic(raw)
        if topic.id in seen:
            raise TaxonomyError(f"Дублирующийся идентификатор темы: {topic.id}")
        seen.add(topic.id)
        topics.append(topic)

    ids = {topic.id for topic in topics}
    for topic in topics:
        if topic.parent_id is not None and topic.parent_id not in ids:
            raise TaxonomyError(
                f"У темы {topic.id} указан несуществующий родитель: {topic.parent_id}"
            )
    _validate_cycles(topics)

    return Taxonomy(version=version, topics=topics)


def _parse_topic(raw: dict) -> Topic:
    """Разобрать одну тему таксономии."""
    topic_id = raw.get("id")
    name = raw.get("name")
    parent_id = raw.get("parent_id")
    status = raw.get("status", "candidate")
    description = raw.get("description", "")
    aliases = raw.get("aliases", [])

    if not isinstance(topic_id, str) or not topic_id.strip():
        raise TaxonomyError("У темы отсутствует непустой id.")
    if not isinstance(name, str) or not name.strip():
        raise TaxonomyError(f"У темы {topic_id} отсутствует непустое name.")
    if parent_id is not None and not isinstance(parent_id, str):
        raise TaxonomyError(f"У темы {topic_id} parent_id должен быть строкой или null.")
    if status not in VALID_STATUSES:
        raise TaxonomyError(f"У темы {topic_id} недопустимый статус: {status}")
    if not isinstance(description, str):
        raise TaxonomyError(f"У темы {topic_id} описание должно быть строкой.")
    if not isinstance(aliases, list) or any(not isinstance(alias, str) for alias in aliases):
        raise TaxonomyError(f"У темы {topic_id} aliases должно быть списком строк.")

    return Topic(
        id=topic_id,
        name=name,
        parent_id=parent_id,
        status=status,
        description=description,
        aliases=list(aliases),
    )


def _validate_cycles(topics: list[Topic]) -> None:
    """Не допустить циклы в иерархии тем."""
    by_id = {topic.id: topic for topic in topics}
    for topic in topics:
        visited = {topic.id}
        current = topic
        while current.parent_id is not None:
            if current.parent_id in visited:
                raise TaxonomyError(f"В таксономии обнаружен цикл у темы: {topic.id}")
            visited.add(current.parent_id)
            parent = by_id.get(current.parent_id)
            if parent is None:
                break
            current = parent
