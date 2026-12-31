import json

import pytest

from supertool import __version__
from supertool.cli import main
from supertool.installer import MANIFEST_PATH


def test_version_prints_package_version(capsys):
    assert main(["version"]) == 0
    assert capsys.readouterr().out.strip() == __version__


def test_help_command_prints_general_help(capsys):
    assert main(["help"]) == 0
    out = capsys.readouterr().out
    assert "usage:" in out
    assert "bootstrap" in out
    assert "version" in out
    assert "help" in out


def test_help_for_command_prints_command_usage(capsys):
    assert main(["help", "bootstrap"]) == 0
    out = capsys.readouterr().out
    assert "usage:" in out
    assert "research" in out
    assert "--workspace" in out


def test_help_rejects_unknown_command(capsys):
    assert main(["help", "unknown"]) == 1
    assert "неизвестная команда" in capsys.readouterr().err


def test_command_is_required(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main([])
    assert excinfo.value.code == 2
    assert "command" in capsys.readouterr().err


def test_unknown_command_is_rejected(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["unknown"])
    assert excinfo.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_bootstrap_profile_is_required(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["bootstrap"])
    assert excinfo.value.code == 2
    assert "profile" in capsys.readouterr().err


def test_bootstrap_profile_must_be_known(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["bootstrap", "unknown-profile"])
    assert excinfo.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_research_profile_installs_only_researcher_agent(tmp_path, capsys):
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    assert main(["bootstrap", "research", "--workspace", str(workspace)]) == 0
    capsys.readouterr()

    assert (workspace / ".opencode" / "agents" / "researcher.md").is_file()
    assert not (workspace / ".opencode" / "agents" / "architect.md").exists()
    assert not (workspace / ".opencode" / "agents" / "developer.md").exists()

    manifest = json.loads((workspace / MANIFEST_PATH).read_text(encoding="utf-8"))
    assert ".opencode/agents/researcher.md" in manifest["files"]
    assert not any(
        rel.startswith(".opencode/agents/architect") for rel in manifest["files"]
    )
    assert not any(
        rel.startswith(".opencode/agents/developer") for rel in manifest["files"]
    )


def test_architecture_profile_installs_only_architect_agent(tmp_path, capsys):
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    assert main(["bootstrap", "architecture", "--workspace", str(workspace)]) == 0
    capsys.readouterr()

    assert (workspace / ".opencode" / "agents" / "architect.md").is_file()
    assert not (workspace / ".opencode" / "agents" / "researcher.md").exists()
    assert not (workspace / ".opencode" / "agents" / "developer.md").exists()

    manifest = json.loads((workspace / MANIFEST_PATH).read_text(encoding="utf-8"))
    assert ".opencode/agents/architect.md" in manifest["files"]
    assert not any(
        rel.startswith(".opencode/agents/researcher") for rel in manifest["files"]
    )
    assert not any(
        rel.startswith(".opencode/agents/developer") for rel in manifest["files"]
    )


def test_development_profile_installs_only_developer_agent(tmp_path, capsys):
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    assert main(["bootstrap", "development", "--workspace", str(workspace)]) == 0
    capsys.readouterr()

    assert (workspace / ".opencode" / "agents" / "developer.md").is_file()
    assert not (workspace / ".opencode" / "agents" / "researcher.md").exists()
    assert not (workspace / ".opencode" / "agents" / "architect.md").exists()

    manifest = json.loads((workspace / MANIFEST_PATH).read_text(encoding="utf-8"))
    assert ".opencode/agents/developer.md" in manifest["files"]
    assert not any(
        rel.startswith(".opencode/agents/researcher") for rel in manifest["files"]
    )
    assert not any(
        rel.startswith(".opencode/agents/architect") for rel in manifest["files"]
    )


def test_init_creates_workspace_and_bootstraps(tmp_path, capsys):
    workspace = tmp_path / "new-workspace"

    assert main(["init", str(workspace), "research"]) == 0
    out = capsys.readouterr().out
    assert "Профиль: research" in out
    assert f"Vault: {workspace}" in out
    assert (workspace / ".opencode" / "agents" / "researcher.md").is_file()
    assert (workspace / ".toolkit" / "rules" / "common.md").is_file()
