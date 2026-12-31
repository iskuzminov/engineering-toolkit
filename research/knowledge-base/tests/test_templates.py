import pytest

from toolkit_kb.errors import MetadataError
from toolkit_kb.metadata import parse_frontmatter
from toolkit_kb.templates import NOTE_TYPES, load_template, template_path, validate_template


@pytest.mark.parametrize("note_type", NOTE_TYPES)
def test_template_header_matches_contract(note_type):
    text = load_template(note_type)
    validate_template(note_type, text)
    metadata, body = parse_frontmatter(text)
    assert metadata["type"] == note_type
    assert metadata["tags"] == []
    assert body.startswith(f"# ")


def test_all_note_templates_exist():
    assert {path.stem for path in template_path("article").parent.glob("*.md")} == set(NOTE_TYPES)


def test_book_template_has_optional_header_fields():
    metadata, _ = parse_frontmatter(load_template("book"))
    assert metadata["authors"] == []
    assert metadata["language"] == ""


def test_unknown_template_is_rejected():
    with pytest.raises(MetadataError, match="не найден"):
        load_template("unknown")


def test_template_without_h1_is_rejected():
    text = (
        "---\n"
        "id: \"{{id}}\"\n"
        "type: article\n"
        "title: \"{{title}}\"\n"
        "created: \"{{created}}\"\n"
        "updated: \"{{updated}}\"\n"
        "tags: []\n"
        "---\n"
    )
    with pytest.raises(MetadataError, match="H1"):
        validate_template("article", text)
