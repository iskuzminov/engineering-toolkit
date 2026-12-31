import pytest

from toolkit_kb.errors import MetadataError
from toolkit_kb.metadata import Note, parse_note, render_note, validate_metadata


def make_metadata(**overrides):
    metadata = {
        "id": "01JTESTID",
        "type": "article",
        "title": "Тестовая статья",
        "source": "https://example.com/article",
        "created": "2026-12-31",
        "updated": "2026-12-31",
        "tags": ["system-design/api-design"],
    }
    metadata.update(overrides)
    return metadata


def test_render_and_parse_roundtrip():
    metadata = make_metadata(authors=["Автор"], custom="значение")
    body = "# Тестовая статья\n\nСвободный текст заметки.\n"

    text = render_note(metadata, body)
    note = parse_note(text)

    assert note.metadata == metadata
    assert note.body == body


def test_parse_without_optional_source_and_with_extra_fields():
    metadata = {
        "id": "01JTESTID",
        "type": "note",
        "title": "Заметка",
        "created": "2026-12-31",
        "updated": "2026-12-31 10:00:00",
        "tags": [],
        "status": "",
        "kind": "practice",
        "extra": {"nested": [1, 2]},
    }
    note = parse_note(render_note(metadata, "# Заметка\n"))
    assert note.metadata["extra"] == {"nested": [1, 2]}
    assert note.body == "# Заметка\n"


def test_parse_note_rejects_missing_frontmatter():
    with pytest.raises(MetadataError):
        parse_note("# Заметка без frontmatter")


def test_validate_rejects_missing_required_field():
    metadata = make_metadata()
    del metadata["title"]
    with pytest.raises(MetadataError, match="title"):
        validate_metadata(metadata)


@pytest.mark.parametrize("field", ["id", "type", "title"])
def test_validate_rejects_empty_required_string(field):
    with pytest.raises(MetadataError):
        validate_metadata(make_metadata(**{field: " "}))


def test_validate_rejects_invalid_date():
    with pytest.raises(MetadataError, match="created"):
        validate_metadata(make_metadata(created="31.12.2026"))


def test_validate_rejects_tags_not_list():
    with pytest.raises(MetadataError, match="tags"):
        validate_metadata(make_metadata(tags="system-design"))


def test_validate_rejects_non_string_tag():
    with pytest.raises(MetadataError, match="tags"):
        validate_metadata(make_metadata(tags=["ok", 1]))


def test_validate_rejects_invalid_authors():
    with pytest.raises(MetadataError, match="authors"):
        validate_metadata(make_metadata(authors="Автор"))


def test_parse_note_rejects_broken_yaml():
    text = "---\nid: [\n---\n\n# Заметка\n"
    with pytest.raises(MetadataError):
        parse_note(text)


def test_validate_note_accepts_dataclass():
    validate_metadata(make_metadata())
    note = Note(metadata=make_metadata(), body="# Заголовок\n")
    assert note.body == "# Заголовок\n"
