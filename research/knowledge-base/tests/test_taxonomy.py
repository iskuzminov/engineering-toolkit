import pytest

from toolkit_kb.errors import TaxonomyError
from toolkit_kb.taxonomy import BUILTIN_TAXONOMY_PATH, load_taxonomy


def write_taxonomy(tmp_path, content: str):
    path = tmp_path / "taxonomy.yaml"
    path.write_text(content, encoding="utf-8")
    return path


def test_builtin_taxonomy_is_valid_original_v1():
    taxonomy = load_taxonomy()
    assert taxonomy.version == 1
    assert len(taxonomy.topics) == 79
    by_id = taxonomy.by_id()
    assert "system-design" in by_id
    assert by_id["system-design"].parent_id is None
    assert by_id["capacity-planning"].parent_id == "system-design"
    assert BUILTIN_TAXONOMY_PATH.is_file()


def test_missing_aliases_defaults_to_empty_list(tmp_path):
    path = write_taxonomy(
        tmp_path,
        "version: 1\ntopics:\n"
        "  - id: root\n    name: Корень\n    parent_id: null\n    status: active\n",
    )
    taxonomy = load_taxonomy(path)
    assert taxonomy.topics[0].aliases == []
    assert taxonomy.topics[0].description == ""


def test_duplicate_id_is_rejected(tmp_path):
    path = write_taxonomy(
        tmp_path,
        "version: 1\ntopics:\n"
        "  - id: root\n    name: Корень\n    status: active\n"
        "  - id: root\n    name: Дубль\n    status: active\n",
    )
    with pytest.raises(TaxonomyError, match="Дублирующийся"):
        load_taxonomy(path)


def test_missing_parent_is_rejected(tmp_path):
    path = write_taxonomy(
        tmp_path,
        "version: 1\ntopics:\n"
        "  - id: child\n    name: Ребёнок\n    parent_id: missing\n    status: active\n",
    )
    with pytest.raises(TaxonomyError, match="несуществующий родитель"):
        load_taxonomy(path)


def test_invalid_status_is_rejected(tmp_path):
    path = write_taxonomy(
        tmp_path,
        "version: 1\ntopics:\n"
        "  - id: root\n    name: Корень\n    status: archived\n",
    )
    with pytest.raises(TaxonomyError, match="статус"):
        load_taxonomy(path)


def test_cycle_is_rejected(tmp_path):
    path = write_taxonomy(
        tmp_path,
        "version: 1\ntopics:\n"
        "  - id: a\n    name: A\n    parent_id: b\n    status: active\n"
        "  - id: b\n    name: B\n    parent_id: a\n    status: active\n",
    )
    with pytest.raises(TaxonomyError, match="цикл"):
        load_taxonomy(path)


def test_invalid_version_is_rejected(tmp_path):
    path = write_taxonomy(tmp_path, "version: 0\ntopics: []\n")
    with pytest.raises(TaxonomyError, match="Версия"):
        load_taxonomy(path)
