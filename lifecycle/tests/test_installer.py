import json
import shutil
from pathlib import Path

from toolkit import __version__
from toolkit.cli import main
from toolkit.installer import MANIFEST_PATH, sha256_file

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "testing" / "test-workspace" / "fixtures"


def make_workspace(tmp_path: Path) -> Path:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    shutil.copytree(FIXTURES, workspace, dirs_exist_ok=True)
    return workspace


def read_manifest(workspace: Path) -> dict:
    return json.loads((workspace / MANIFEST_PATH).read_text(encoding="utf-8"))


def test_bootstrap_installs_files_and_preserves_user_files(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    user_config = (workspace / "opencode.jsonc").read_bytes()
    user_note = (workspace / "research" / "Notes" / "example-note.md").read_bytes()

    assert main(["bootstrap", str(workspace)]) == 0
    out = capsys.readouterr().out
    assert __version__ in out

    for rel_path in (
        ".toolkit/rules/common.md",
        ".toolkit/templates/adr.md",
        ".toolkit/templates/artifact-note.md",
        ".opencode/opencode.json",
        ".opencode/agents/researcher.md",
        ".opencode/agents/architect.md",
        ".opencode/agents/developer.md",
        ".opencode/skills/technical-research/SKILL.md",
        ".opencode/skills/architecture-design/SKILL.md",
        ".opencode/skills/technical-writing/SKILL.md",
        ".opencode/skills/code-review/SKILL.md",
    ):
        assert (workspace / rel_path).is_file(), rel_path

    assert (workspace / "opencode.jsonc").read_bytes() == user_config
    assert (workspace / "research" / "Notes" / "example-note.md").read_bytes() == user_note

    manifest = read_manifest(workspace)
    assert manifest["toolkit_version"] == __version__
    assert ".opencode/opencode.json" in manifest["files"]
    assert ".toolkit/manifest.json" not in manifest["files"]

    config = json.loads((workspace / ".opencode" / "opencode.json").read_text(encoding="utf-8"))
    assert config["instructions"] == [".toolkit/rules/common.md"]
    assert config["plugins"][0] == "@upstash/context7-opencode@0.2.2"


def test_bootstrap_is_idempotent(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    assert main(["bootstrap", str(workspace)]) == 0
    capsys.readouterr()
    manifest_before = (workspace / MANIFEST_PATH).read_bytes()
    config_before = (workspace / ".opencode" / "opencode.json").read_bytes()

    assert main(["bootstrap", str(workspace)]) == 0
    out = capsys.readouterr().out
    assert "Записано файлов" not in out
    assert (workspace / MANIFEST_PATH).read_bytes() == manifest_before
    assert (workspace / ".opencode" / "opencode.json").read_bytes() == config_before


def test_bootstrap_does_not_overwrite_conflicting_file(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    target = workspace / ".opencode" / "opencode.json"
    target.parent.mkdir(parents=True)
    target.write_text('{"user": true}\n', encoding="utf-8")

    assert main(["bootstrap", str(workspace)]) == 0
    out = capsys.readouterr().out
    assert "Пропущен файл, изменённый пользователем: .opencode/opencode.json" in out
    assert target.read_text(encoding="utf-8") == '{"user": true}\n'


def test_update_requires_installation(tmp_path, capsys):
    workspace = tmp_path / "empty"
    workspace.mkdir()
    assert main(["update", str(workspace)]) == 1
    assert "не установлен" in capsys.readouterr().out


def test_update_restores_missing_and_updates_unmodified_files(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    assert main(["bootstrap", str(workspace)]) == 0
    capsys.readouterr()

    config = workspace / ".opencode" / "opencode.json"
    config.unlink()

    old_agent = workspace / ".opencode" / "agents" / "researcher.md"
    old_content = "---\ndescription: old\nmode: all\n---\n\nold\n"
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


def test_status_reports_install_state(tmp_path, capsys):
    workspace = make_workspace(tmp_path)
    assert main(["status", str(workspace)]) == 1
    assert "не установлен" in capsys.readouterr().out

    assert main(["bootstrap", str(workspace)]) == 0
    capsys.readouterr()
    assert main(["status", str(workspace)]) == 0
    out = capsys.readouterr().out
    assert f"Версия Toolkit: {__version__}" in out
    assert "ok        .opencode/opencode.json" in out

    (workspace / ".toolkit" / "rules" / "common.md").write_text("изменено\n", encoding="utf-8")
    assert main(["status", str(workspace)]) == 0
    out = capsys.readouterr().out
    assert "modified  .toolkit/rules/common.md" in out
