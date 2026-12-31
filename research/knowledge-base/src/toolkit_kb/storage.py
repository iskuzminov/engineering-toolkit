"""SQLite-хранилище базы знаний: схема, версия и проекция тем."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from pathlib import Path

from toolkit_kb.errors import SchemaVersionError
from toolkit_kb.taxonomy import Topic

DB_FILENAME = "kb.sqlite3"
SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS artifacts (
  id TEXT PRIMARY KEY, type TEXT, title TEXT, url TEXT UNIQUE,
  created TEXT, updated TEXT, content_hash TEXT
);
CREATE TABLE IF NOT EXISTS artifact_topics (
  artifact_id TEXT, topic_id TEXT, relevance REAL,
  method TEXT, review_status TEXT, assigned_at TEXT,
  PRIMARY KEY (artifact_id, topic_id)
);
CREATE TABLE IF NOT EXISTS classification_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT, artifact_id TEXT, topic_id TEXT,
  relevance REAL, action TEXT, changed_at TEXT
);
CREATE TABLE IF NOT EXISTS interest_signals (
  id TEXT PRIMARY KEY, artifact_id TEXT, kind TEXT, strength REAL DEFAULT 1.0, occurred_at TEXT
);
CREATE TABLE IF NOT EXISTS topics (
  id TEXT PRIMARY KEY, name TEXT, parent_id TEXT, status TEXT
);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    """Открыть соединение с базой знаний."""
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def get_schema_version(db_path: Path) -> int:
    """Вернуть версию схемы существующей базы."""
    connection = connect(db_path)
    try:
        return int(connection.execute("PRAGMA user_version").fetchone()[0])
    finally:
        connection.close()


def ensure_compatible_schema(db_path: Path) -> None:
    """Проверить, что существующая база использует поддерживаемую версию схемы."""
    version = get_schema_version(db_path)
    if version != SCHEMA_VERSION:
        raise SchemaVersionError(
            f"Несовместимая версия схемы базы знаний: {version} "
            f"(поддерживается {SCHEMA_VERSION})."
        )


def init_storage(db_path: Path, topics: Iterable[Topic] | None = None) -> None:
    """Создать схему SQLite и при необходимости синхронизировать темы."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = connect(db_path)
    try:
        version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        if version == 0:
            connection.executescript(SCHEMA)
            connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        elif version != SCHEMA_VERSION:
            raise SchemaVersionError(
                f"Несовместимая версия схемы базы знаний: {version} "
                f"(поддерживается {SCHEMA_VERSION})."
            )
        if topics is not None:
            sync_topics(connection, topics)
        connection.commit()
    finally:
        connection.close()


def sync_topics(connection: sqlite3.Connection, topics: Iterable[Topic]) -> None:
    """Синхронизировать проекцию тем таксономии в таблицу topics."""
    for topic in topics:
        connection.execute(
            """
            INSERT INTO topics (id, name, parent_id, status)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
              name = excluded.name,
              parent_id = excluded.parent_id,
              status = excluded.status
            """,
            (topic.id, topic.name, topic.parent_id, topic.status),
        )
