"""Установка Toolkit Core и OpenCode Adapter в Workspace."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from toolkit import __version__

TOOLKIT_DIR = ".toolkit"
MANIFEST_NAME = "manifest.json"
MANIFEST_PATH = f"{TOOLKIT_DIR}/{MANIFEST_NAME}"


class ToolkitNotInstalledError(RuntimeError):
    """Toolkit ещё не установлен в Workspace."""


class ToolkitSourceError(RuntimeError):
    """Не удалось найти исходники Toolkit."""


def find_source_root() -> Path:
    """Найти корень репозитория Toolkit с содержимым Core и адаптера."""
    candidates: list[Path] = []
    env_source = os.environ.get("TOOLKIT_SOURCE")
    if env_source:
        candidates.append(Path(env_source).expanduser())
    candidates.append(Path(__file__).resolve())

    for start in candidates:
        for path in (start, *start.parents):
            if (path / "core" / "manifest.yaml").is_file() and (
                path / "adapters" / "opencode" / "manifest.yaml"
            ).is_file():
                return path
    raise ToolkitSourceError("Не найдены исходники Toolkit (core/ и adapters/opencode/).")


def sha256_bytes(data: bytes) -> str:
    """Вернуть SHA-256 содержимого в шестнадцатеричном виде."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """Вернуть SHA-256 содержимого файла."""
    return sha256_bytes(path.read_bytes())


def _split_frontmatter(text: str) -> tuple[dict, str]:
    """Разделить Markdown с YAML frontmatter на метаданные и тело."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    meta = yaml.safe_load(text[4:end]) or {}
    body = text[end + len("\n---\n") :].lstrip("\n")
    return meta, body


def _render_opencode_agent(source: Path, agent_mode: str) -> bytes:
    """Сформировать определение агента для OpenCode из переносимого файла Core."""
    meta, body = _split_frontmatter(source.read_text(encoding="utf-8"))
    description = str(meta.get("description", "")).strip()
    lines = ["---", f"description: {description}", f"mode: {agent_mode}", "---", "", body]
    return ("\n".join(lines).rstrip("\n") + "\n").encode("utf-8")


def _collect_core_files(source_root: Path, target_dir: str) -> dict[str, bytes]:
    """Собрать переносимые файлы Toolkit Core."""
    core = source_root / "core"
    files: dict[str, bytes] = {}

    for path in sorted((core / "rules").glob("*.md")):
        files[f"{TOOLKIT_DIR}/rules/{path.name}"] = path.read_bytes()

    for path in sorted((core / "templates").glob("*.md")):
        files[f"{TOOLKIT_DIR}/templates/{path.name}"] = path.read_bytes()

    for skill_dir in sorted((core / "skills").iterdir()):
        if not skill_dir.is_dir():
            continue
        for path in sorted(skill_dir.rglob("*")):
            if path.is_file():
                rel = path.relative_to(skill_dir).as_posix()
                files[f"{target_dir}/skills/{skill_dir.name}/{rel}"] = path.read_bytes()

    return files


def _collect_adapter_settings(source_root: Path) -> tuple[Path, str, str, str]:
    """Прочитать настройки адаптера OpenCode из его манифеста."""
    adapter_dir = source_root / "adapters" / "opencode"
    manifest = yaml.safe_load((adapter_dir / "manifest.yaml").read_text(encoding="utf-8")) or {}
    install = manifest.get("install", {})
    target_dir = str(install.get("directory", ".opencode")).strip("/")
    config_name = str(install.get("config", "opencode.json"))
    agent_mode = str(install.get("agent_mode", "all"))
    return adapter_dir, target_dir, config_name, agent_mode


def collect_managed_files(source_root: Path | None = None) -> dict[str, bytes]:
    """Собрать все управляемые файлы Toolkit для установки в Workspace."""
    root = source_root or find_source_root()
    adapter_dir, target_dir, config_name, agent_mode = _collect_adapter_settings(root)

    files = _collect_core_files(root, target_dir)

    for path in sorted((root / "core" / "agents").glob("*.md")):
        files[f"{target_dir}/agents/{path.name}"] = _render_opencode_agent(path, agent_mode)

    files[f"{target_dir}/{config_name}"] = (adapter_dir / config_name).read_bytes()
    return files


def load_manifest(workspace: Path) -> dict | None:
    """Прочитать манифест установки Workspace, если он есть."""
    path = workspace / MANIFEST_PATH
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Повреждён манифест установки: {path}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        raise ValueError(f"Некорректный манифест установки: {path}")
    return data


@dataclass
class InstallResult:
    """Результат установки или обновления."""

    toolkit_version: str
    workspace: Path
    written: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)


def install(
    workspace: Path,
    source_root: Path | None = None,
    *,
    require_existing: bool = False,
) -> InstallResult:
    """Установить или обновить управляемые файлы Workspace."""
    workspace = workspace.resolve()
    old_manifest = load_manifest(workspace)
    if require_existing and old_manifest is None:
        raise ToolkitNotInstalledError(f"Toolkit не установлен в {workspace}")

    old_files: dict[str, str] = dict(old_manifest.get("files", {})) if old_manifest else {}
    desired = collect_managed_files(source_root)
    result = InstallResult(toolkit_version=__version__, workspace=workspace)
    managed: dict[str, str] = {}

    for rel_path, content in sorted(desired.items()):
        target = workspace / rel_path
        new_hash = sha256_bytes(content)
        managed[rel_path] = new_hash

        if target.exists():
            current_hash = sha256_file(target)
            if current_hash == new_hash:
                continue
            if rel_path not in old_files or old_files[rel_path] != current_hash:
                result.conflicts.append(rel_path)
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        result.written.append(rel_path)

    for rel_path in sorted(set(old_files) - set(desired)):
        target = workspace / rel_path
        if not target.exists():
            continue
        if sha256_file(target) == old_files[rel_path]:
            target.unlink()
            result.removed.append(rel_path)
        else:
            result.conflicts.append(rel_path)

    manifest = {"toolkit_version": __version__, "files": managed}
    manifest_path = workspace / MANIFEST_PATH
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result


@dataclass
class FileStatus:
    """Состояние управляемого файла."""

    path: str
    state: str


def get_status(workspace: Path) -> tuple[str, list[FileStatus]] | None:
    """Вернуть версию установленного Toolkit и состояния файлов."""
    workspace = workspace.resolve()
    manifest = load_manifest(workspace)
    if manifest is None:
        return None
    statuses: list[FileStatus] = []
    for rel_path, expected_hash in sorted(manifest["files"].items()):
        target = workspace / rel_path
        if not target.exists():
            state = "missing"
        elif sha256_file(target) == expected_hash:
            state = "ok"
        else:
            state = "modified"
        statuses.append(FileStatus(rel_path, state))
    return str(manifest.get("toolkit_version", "")), statuses
