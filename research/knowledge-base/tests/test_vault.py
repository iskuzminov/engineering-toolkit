import sqlite3
from pathlib import Path

import pytest

from toolkit_kb.errors import SchemaVersionError, VaultError
from toolkit_kb.storage import DB_FILENAME, SCHEMA_VERSION, connect
from toolkit_kb.taxonomy import BUILTIN_TAXONOMY_PATH, load_taxonomy
from toolkit_kb.vault import CONTENT_DIRS, SERVICE_DIR, init_vault

ROOT = Path(__file__).resolve().parents[3]
PRESET_DIR = ROOT / "presets" / "obsidian"


def test_init_vault_creates_structure_taxonomy_storage_and_preset(tmp_path):
    vault = tmp_path / "vault"

    result = init_vault(vault, PRESET_DIR)

    for name in CONTENT_DIRS:
        assert (vault / name).is_dir(), name

    taxonomy_path = vault / SERVICE_DIR / "taxonomy.yaml"
    assert taxonomy_path.read_bytes() == BUILTIN_TAXONOMY_PATH.read_bytes()

    db_path = vault / SERVICE_DIR / DB_FILENAME
    assert db_path.is_file()
    connection = connect(db_path)
    try:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        assert connection.execute("SELECT COUNT(*) FROM topics").fetchone()[0] == len(
            load_taxonomy().topics
        )
    finally:
        connection.close()

    assert (vault / ".obsidian" / "appearance.json").is_file()
    assert (vault / ".obsidian" / "community-plugins.json").is_file()
    assert (vault / ".obsidian" / "plugins" / "notebook-navigator" / "main.js").is_file()
    assert (vault / ".obsidian" / "themes" / "Minimal" / "theme.css").is_file()
    assert (vault / ".kb" / "fonts" / "GolosText-Variable.ttf").is_file()
    assert ".kb/taxonomy.yaml" in result.created
    assert ".kb/kb.sqlite3" in result.created


def test_init_vault_preserves_user_files_and_is_idempotent(tmp_path):
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "Notes").mkdir()
    user_note = vault / "Notes" / "user-note.md"
    user_note.write_text("# Пользовательская заметка\n", encoding="utf-8")
    (vault / ".obsidian").mkdir()
    user_appearance = vault / ".obsidian" / "appearance.json"
    user_appearance.write_text('{"cssTheme": "UserTheme"}\n', encoding="utf-8")
    service = vault / SERVICE_DIR
    service.mkdir()
    custom_taxonomy = service / "taxonomy.yaml"
    custom_taxonomy.write_text(
        "version: 1\ntopics:\n"
        "  - id: custom\n    name: Своя тема\n    parent_id: null\n    status: active\n",
        encoding="utf-8",
    )

    first = init_vault(vault, PRESET_DIR)
    assert user_note.read_text(encoding="utf-8") == "# Пользовательская заметка\n"
    assert user_appearance.read_text(encoding="utf-8") == '{"cssTheme": "UserTheme"}\n'
    assert "Notes" in first.kept
    assert ".obsidian/appearance.json" in first.kept
    assert ".kb/taxonomy.yaml" in first.kept
    connection = connect(vault / SERVICE_DIR / DB_FILENAME)
    try:
        ids = [row[0] for row in connection.execute("SELECT id FROM topics")]
        assert ids == ["custom"]
    finally:
        connection.close()

    snapshot = {
        path.relative_to(vault).as_posix(): path.read_bytes()
        for path in vault.rglob("*")
        if path.is_file()
    }
    second = init_vault(vault, PRESET_DIR)
    assert second.created == []
    after = {
        path.relative_to(vault).as_posix(): path.read_bytes()
        for path in vault.rglob("*")
        if path.is_file()
    }
    assert after == snapshot


def test_init_vault_rejects_incompatible_schema(tmp_path):
    vault = tmp_path / "vault"
    service = vault / SERVICE_DIR
    service.mkdir(parents=True)
    db_path = service / DB_FILENAME
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA user_version = 99")
    connection.close()

    with pytest.raises(SchemaVersionError):
        init_vault(vault, PRESET_DIR)


def test_init_vault_rejects_file_as_vault_path(tmp_path):
    file_path = tmp_path / "vault"
    file_path.write_text("not a directory", encoding="utf-8")

    with pytest.raises(VaultError):
        init_vault(file_path, PRESET_DIR)
