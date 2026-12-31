"""Тесты модуля управления артефактами toolkit_kb.artifact."""

from __future__ import annotations

from pathlib import Path

import pytest

from toolkit_kb.artifact import (
    TYPE_COLLECTIONS,
    _find_related_artifacts,
    _generate_artifact_id,
    _slugify,
    create_artifact,
    get_artifact,
    search_artifacts,
)
from toolkit_kb.storage import DB_FILENAME, init_storage
from toolkit_kb.taxonomy import load_taxonomy


def _init_vault_and_db(tmp_path: Path) -> tuple[Path, Path]:
    """Инициализировать временный Vault и БД."""
    vault_path = tmp_path / "vault"
    db_path = tmp_path / ".kb" / DB_FILENAME
    taxonomy = load_taxonomy()
    init_storage(db_path, taxonomy.topics)
    return vault_path, db_path


def test_slugify():
    assert _slugify("Hello World") == "hello-world"
    assert _slugify("Привет, мир!") == "привет-мир"
    assert _slugify("---") == "artifact"


def test_generate_artifact_id_deterministic():
    id1 = _generate_artifact_id("Spring gRPC", "https://spring.io/projects/spring-grpc")
    id2 = _generate_artifact_id("Spring gRPC", "https://spring.io/projects/spring-grpc")
    assert id1 == id2
    assert id1.startswith("spring-grpc-")


def test_type_collections_cover_types():
    assert "link" in TYPE_COLLECTIONS
    assert "tool" in TYPE_COLLECTIONS
    assert "dev" in TYPE_COLLECTIONS
    assert "article" in TYPE_COLLECTIONS


def test_create_link_artifact(tmp_path):
    vault_path, db_path = _init_vault_and_db(tmp_path)

    result = create_artifact(
        vault_path,
        db_path,
        source="https://github.com/sindresorhus/awesome",
        title="awesome",
        description="Кураторский список замечательных списков на GitHub.",
        artifact_type="link",
        topics=["awesome-списки", "подборки ресурсов", "github"],
    )

    assert result["type"] == "link"
    assert result["collection"] == "Links"
    assert result["topics"] == ["awesome-списки", "подборки ресурсов", "github"]

    file_path = vault_path / result["file"]
    assert file_path.is_file()
    text = file_path.read_text(encoding="utf-8")
    assert "# awesome" in text
    assert "https://github.com/sindresorhus/awesome" in text

    # Проверяем frontmatter.
    from toolkit_kb.metadata import parse_frontmatter

    metadata, _body = parse_frontmatter(text)
    assert metadata["id"] == result["id"]
    assert metadata["type"] == "link"
    assert metadata["tags"] == ["awesome-списки", "подборки ресурсов", "github"]


def test_create_tool_artifact(tmp_path):
    vault_path, db_path = _init_vault_and_db(tmp_path)

    result = create_artifact(
        vault_path,
        db_path,
        source="https://likec4.dev/",
        title="LikeC4",
        description="Веб-инструмент для конвертации форматов.",
        artifact_type="tool",
        topics=["инструменты", "веб-сервисы"],
        version="1.0",
        license_="MIT",
        purpose="Конвертация данных",
    )

    assert result["type"] == "tool"
    assert result["collection"] == "Tools"

    file_path = vault_path / result["file"]
    text = file_path.read_text(encoding="utf-8")
    assert "# LikeC4" in text
    assert "**Версия:** 1.0" in text
    assert "**Лицензия:** MIT" in text


def test_create_dev_artifact(tmp_path):
    vault_path, db_path = _init_vault_and_db(tmp_path)

    result = create_artifact(
        vault_path,
        db_path,
        source="https://example.com/dev/spring-boot-setup",
        title="Настройка Spring Boot",
        description="Инструкция по настройке.",
        artifact_type="dev",
        topics=["spring-framework", "java"],
        task="Настроить приложение",
        environment="Java 17, Maven 3.9",
        solution="Добавить плагин в pom.xml",
        code="spring-boot-maven-plugin",
        code_language="xml",
        problems="Плагин не перепаковывает jar → добавить цель repackage",
    )

    assert result["type"] == "dev"
    assert result["collection"] == "Devs"

    text = (vault_path / result["file"]).read_text(encoding="utf-8")
    assert "## Задача" in text
    assert "## Решение" in text
    assert "```xml" in text


def test_get_artifact(tmp_path):
    vault_path, db_path = _init_vault_and_db(tmp_path)

    result = create_artifact(
        vault_path,
        db_path,
        source="https://example.com/x",
        title="Тест",
        description="desc",
        artifact_type="note",
        topics=["тест"],
    )

    artifact = get_artifact(vault_path, db_path, result["id"])
    assert artifact is not None
    assert artifact["id"] == result["id"]
    assert artifact["title"] == "Тест"
    assert artifact["type"] == "note"


def test_get_artifact_not_found(tmp_path):
    vault_path, db_path = _init_vault_and_db(tmp_path)
    assert get_artifact(vault_path, db_path, "неизвестный-id") is None


def test_search_artifacts_by_topic(tmp_path):
    vault_path, db_path = _init_vault_and_db(tmp_path)

    create_artifact(
        vault_path,
        db_path,
        source="https://example.com/a",
        title="Артефакт A",
        description="desc",
        artifact_type="link",
        topics=["spring-framework", "java"],
    )
    create_artifact(
        vault_path,
        db_path,
        source="https://example.com/b",
        title="Артефакт B",
        description="desc",
        artifact_type="tool",
        topics=["grpc", "protobuf"],
    )

    results = search_artifacts(vault_path, db_path, topics=["spring-framework"])
    assert len(results) == 1
    assert results[0]["title"] == "Артефакт A"

    results = search_artifacts(vault_path, db_path, artifact_type="tool")
    assert len(results) == 1
    assert results[0]["title"] == "Артефакт B"


def test_find_related_artifacts(tmp_path):
    vault_path, db_path = _init_vault_and_db(tmp_path)

    create_artifact(
        vault_path,
        db_path,
        source="https://example.com/a",
        title="Spring Boot",
        description="desc",
        artifact_type="dev",
        topics=["spring-framework", "java"],
    )
    create_artifact(
        vault_path,
        db_path,
        source="https://example.com/b",
        title="Spring Initializer",
        description="desc",
        artifact_type="tool",
        topics=["spring-framework"],
    )

    related = _find_related_artifacts(vault_path, ["spring-framework"], "nonexistent", limit=5)
    titles = {t for _i, t, _p in related}
    assert "Spring Boot" in titles
    assert "Spring Initializer" in titles
