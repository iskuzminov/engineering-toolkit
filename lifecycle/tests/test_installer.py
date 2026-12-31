import json
import shutil
from pathlib import Path

import pytest

from supertool import __version__
from supertool.cli import main
from supertool.installer import MANIFEST_PATH, sha256_file
from toolkit_kb.storage import DB_FILENAME
from toolkit_kb.taxonomy import BUILTIN_TAXONOMY_PATH
from toolkit_kb.templates import NOTE_TYPES

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "testing" / "test-workspace" / "fixtures"


def make_workspace(tmp_path: Path) -> Path:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    shutil.copytree(FIXTURES, workspace, dirs_exist_ok=True)
    return workspace


def bootstrap(workspace: Path, *extra: str):
    return main(["bootstrap", "research", "--workspace", str(workspace), *extra])


def read_manifest(workspace: Path) -> dict:
    return json.loads((workspace / MANIFEST_PATH).read_text(encoding="utf-8"))


def test_bootstrap_installs_files_and_preserves_user_files(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    user_config = (workspace / "opencode.jsonc").read_bytes()
    user_note = (workspace / "research" / "Notes" / "example-note.md").read_bytes()
    user_appearance = (workspace / "research" / ".obsidian" / "appearance.json").read_bytes()

    assert bootstrap(workspace, "--vault-name", "research") == 0
    out = capsys.readouterr().out
    assert __version__ in out
    assert "Профиль: research" in out
    assert f"Vault: {workspace / 'research'}" in out

    for rel_path in (
        ".toolkit/rules/common.md",
        ".toolkit/templates/adr.md",
        ".toolkit/templates/notes/article.md",
        ".toolkit/templates/notes/book.md",
        ".toolkit/templates/notes/link.md",
        ".toolkit/templates/notes/tool.md",
        ".toolkit/templates/notes/dev.md",
        ".toolkit/templates/notes/research.md",
        ".toolkit/templates/notes/note.md",
        ".opencode/opencode.json",
        ".opencode/agents/researcher.md",
        ".opencode/skills/technical-research/SKILL.md",
        ".opencode/skills/architecture-design/SKILL.md",
        ".opencode/skills/technical-writing/SKILL.md",
        ".opencode/skills/code-review/SKILL.md",
    ):
        assert (workspace / rel_path).is_file(), rel_path
    assert not (workspace / ".toolkit" / "templates" / "artifact-note.md").exists()
    for note_type in NOTE_TYPES:
        assert (workspace / ".toolkit" / "templates" / "notes" / f"{note_type}.md").is_file()

    vault = workspace / "research"
    for name in ("Books", "Researches", "Articles", "Links", "Tools", "Devs", "Notes"):
        assert (vault / name).is_dir(), name
    assert (vault / ".kb" / "taxonomy.yaml").read_bytes() == BUILTIN_TAXONOMY_PATH.read_bytes()
    assert (vault / ".kb" / DB_FILENAME).is_file()
    assert (vault / ".obsidian" / "community-plugins.json").is_file()
    assert (vault / ".obsidian" / "plugins" / "notebook-navigator" / "main.js").is_file()
    assert (vault / ".kb" / "fonts" / "GolosText-Variable.ttf").is_file()

    assert (workspace / "opencode.jsonc").read_bytes() == user_config
    assert (vault / "Notes" / "example-note.md").read_bytes() == user_note
    assert (vault / ".obsidian" / "appearance.json").read_bytes() == user_appearance

    manifest = read_manifest(workspace)
    assert manifest["toolkit_version"] == __version__
    assert manifest["profile"] == "research"
    assert manifest["vault"] == "research"
    assert ".opencode/opencode.json" in manifest["files"]
    assert ".toolkit/templates/notes/article.md" in manifest["files"]
    assert ".toolkit/manifest.json" not in manifest["files"]
    assert not any(rel.startswith("research/") for rel in manifest["files"])

    config = json.loads((workspace / ".opencode" / "opencode.json").read_text(encoding="utf-8"))
    assert config["instructions"] == [".toolkit/rules/common.md"]
    assert config["plugins"][0] == "@upstash/context7-opencode@0.2.2"


def test_bootstrap_creates_default_vault_in_workspace(tmp_path, capsys):
    workspace = make_workspace(tmp_path)

    assert bootstrap(workspace) == 0

    vault = workspace / ".kbv"
    assert (vault / ".kb" / "taxonomy.yaml").is_file()
    assert (vault / "Notes").is_dir()
    assert read_manifest(workspace)["vault"] == ".kbv"


def test_bootstrap_accepts_external_vault_path(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    external = tmp_path / "external-vault"

    assert bootstrap(workspace, "--vault", str(external)) == 0

    assert (external / ".kb" / "taxonomy.yaml").is_file()
    assert not (workspace / ".kbv").exists()
    assert read_manifest(workspace)["vault"] == str(external.resolve())


def test_bootstrap_requires_profile_and_rejects_exclusive_vault_options(tmp_path, capsys):
    workspace = make_workspace(tmp_path)

    with pytest.raises(SystemExit) as excinfo:
        main(["bootstrap", "--workspace", str(workspace)])
    assert excinfo.value.code == 2

    with pytest.raises(SystemExit) as excinfo:
        bootstrap(workspace, "--vault", str(tmp_path / "v"), "--vault-name", "v")
    assert excinfo.value.code == 2

    with pytest.raises(SystemExit) as excinfo:
        main(["bootstrap", "unknown", "--workspace", str(workspace)])
    assert excinfo.value.code == 2


def test_bootstrap_is_idempotent(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    assert bootstrap(workspace, "--vault-name", "research") == 0
    capsys.readouterr()
    manifest_before = (workspace / MANIFEST_PATH).read_bytes()
    config_before = (workspace / ".opencode" / "opencode.json").read_bytes()
    vault = workspace / "research"
    vault_snapshot = {
        path.relative_to(vault).as_posix(): path.read_bytes()
        for path in vault.rglob("*")
        if path.is_file()
    }

    assert bootstrap(workspace, "--vault-name", "research") == 0
    out = capsys.readouterr().out
    assert "Записано файлов" not in out
    assert "Подготовлено файлов Vault" not in out
    assert (workspace / MANIFEST_PATH).read_bytes() == manifest_before
    assert (workspace / ".opencode" / "opencode.json").read_bytes() == config_before
    after = {
        path.relative_to(vault).as_posix(): path.read_bytes()
        for path in vault.rglob("*")
        if path.is_file()
    }
    assert after == vault_snapshot


def test_bootstrap_does_not_overwrite_conflicting_file(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    target = workspace / ".opencode" / "opencode.json"
    target.parent.mkdir(parents=True)
    target.write_text('{"user": true}\n', encoding="utf-8")

    assert bootstrap(workspace) == 0
    out = capsys.readouterr().out
    assert "Пропущен файл, изменённый пользователем: .opencode/opencode.json" in out
    assert target.read_text(encoding="utf-8") == '{"user": true}\n'


def test_update_requires_installation(tmp_path, capsys):
    workspace = tmp_path / "empty"
    workspace.mkdir()
    assert main(["update", str(workspace)]) == 1
    assert "не установлен" in capsys.readouterr().out


def test_update_restores_managed_files_but_not_vault(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    assert bootstrap(workspace, "--vault-name", "research") == 0
    capsys.readouterr()

    vault = workspace / "research"
    user_note = vault / "Notes" / "example-note.md"
    user_note_before = user_note.read_bytes()
    preset_file = vault / ".obsidian" / "community-plugins.json"
    preset_file.unlink()

    config = workspace / ".opencode" / "opencode.json"
    config.unlink()

    old_agent = workspace / ".opencode" / "agents" / "researcher.md"
    old_content = "---\ndescription: old\nmode: all\n---\n\nold\n"
    old_agent.parent.mkdir(parents=True, exist_ok=True)
    old_agent.write_text(old_content, encoding="utf-8")
    manifest = read_manifest(workspace)
    manifest["files"][".opencode/agents/researcher.md"] = sha256_file(old_agent)
    (workspace / MANIFEST_PATH).write_text(json.dumps(manifest), encoding="utf-8")

    modified_rule = workspace / ".toolkit" / "rules" / "common.md"
    modified_rule.write_text("пользовательская правка\n", encoding="utf-8")

    assert main(["update", str(workspace)]) == 0
    out = capsys.readouterr().out
    assert "Пропущен файл, изменённый пользователем: .toolkit/rules/common.md" in out
    assert config.is_file()
    assert old_agent.read_text(encoding="utf-8") != old_content
    assert modified_rule.read_text(encoding="utf-8") == "пользовательская правка\n"
    assert user_note.read_bytes() == user_note_before
    assert not preset_file.exists()


def test_update_supports_manifest_without_profile(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    assert bootstrap(workspace) == 0
    capsys.readouterr()
    manifest = read_manifest(workspace)
    notes_prefix = ".toolkit/templates/notes/"
    manifest.pop("profile", None)
    manifest.pop("vault", None)
    manifest["files"] = {
        rel: digest for rel, digest in manifest["files"].items() if not rel.startswith(notes_prefix)
    }
    shutil.rmtree(workspace / ".toolkit" / "templates" / "notes")
    (workspace / MANIFEST_PATH).write_text(json.dumps(manifest), encoding="utf-8")

    assert main(["update", str(workspace)]) == 0

    updated = read_manifest(workspace)
    assert "profile" not in updated
    assert "vault" not in updated
    assert (workspace / ".kbv" / ".kb" / "taxonomy.yaml").is_file()


def test_status_reports_install_state_and_profile(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    assert main(["status", str(workspace)]) == 1
    assert "не установлен" in capsys.readouterr().out

    assert bootstrap(workspace, "--vault-name", "research") == 0
    capsys.readouterr()
    assert main(["status", str(workspace)]) == 0
    out = capsys.readouterr().out
    assert f"Версия Toolkit: {__version__}" in out
    assert "Профиль: research" in out
    assert f"Vault: {workspace / 'research'}" in out
    assert "ok        .opencode/opencode.json" in out

    (workspace / ".toolkit" / "rules" / "common.md").write_text("изменено\n", encoding="utf-8")
    assert main(["status", str(workspace)]) == 0
    out = capsys.readouterr().out
    assert "modified  .toolkit/rules/common.md" in out
