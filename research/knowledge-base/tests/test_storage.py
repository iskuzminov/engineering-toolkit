import sqlite3

import pytest

from toolkit_kb.errors import SchemaVersionError
from toolkit_kb.storage import (
    DB_FILENAME,
    SCHEMA_VERSION,
    connect,
    ensure_compatible_schema,
    get_schema_version,
    init_storage,
)
from toolkit_kb.taxonomy import load_taxonomy


def test_init_storage_creates_schema_and_syncs_topics(tmp_path):
    db_path = tmp_path / DB_FILENAME
    taxonomy = load_taxonomy()

    init_storage(db_path, taxonomy.topics)

    assert db_path.is_file()
    assert get_schema_version(db_path) == SCHEMA_VERSION
    connection = connect(db_path)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {
            "artifacts",
            "artifact_topics",
            "classification_history",
            "interest_signals",
            "topics",
        } <= tables
        count = connection.execute("SELECT COUNT(*) FROM topics").fetchone()[0]
        assert count == len(taxonomy.topics)
        row = connection.execute(
            "SELECT id, name, parent_id, status FROM topics WHERE id = ?",
            ("capacity-planning",),
        ).fetchone()
        assert row["name"] == "Оценка нагрузки и ёмкости"
        assert row["parent_id"] == "system-design"
        assert row["status"] == "active"
    finally:
        connection.close()


def test_init_storage_is_idempotent(tmp_path):
    db_path = tmp_path / DB_FILENAME
    taxonomy = load_taxonomy()
    init_storage(db_path, taxonomy.topics)
    init_storage(db_path, taxonomy.topics)

    connection = connect(db_path)
    try:
        assert connection.execute("SELECT COUNT(*) FROM topics").fetchone()[0] == len(taxonomy.topics)
    finally:
        connection.close()


def test_incompatible_schema_version_is_rejected(tmp_path):
    db_path = tmp_path / DB_FILENAME
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA user_version = 99")
    connection.close()

    with pytest.raises(SchemaVersionError):
        ensure_compatible_schema(db_path)
    with pytest.raises(SchemaVersionError):
        init_storage(db_path)
