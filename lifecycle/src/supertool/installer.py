"""Установка Toolkit Core, OpenCode Adapter и профилей в Workspace."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from supertool import __version__
from supertool.profiles import PROFILE_NAMES, get_profile
from toolkit_kb.templates import TEMPLATES_DIR
from toolkit_kb.vault import init_vault

TOOLKIT_DIR = ".toolkit"
MANIFEST_NAME = "manifest.json"
MANIFEST_PATH = f"{TOOLKIT_DIR}/{MANIFEST_NAME}"
DEFAULT_VAULT_NAME = ".kbv"

TOOLKIT_RELEASE_OWNER = "iskuzminov"
TOOLKIT_RELEASE_REPO = "engineering-toolkit"
TOOLKIT_BUNDLE_VERSION = "1.0.0"

GITHUB_RELEASES_URL = (
    f"https://github.com/{TOOLKIT_RELEASE_OWNER}/{TOOLKIT_RELEASE_REPO}/releases/download"
)


class SupertoolNotInstalledError(RuntimeError):
    """supertool ещё не установлен в Workspace."""


class SupertoolSourceError(RuntimeError):
    """Не удалось найти исходники Toolkit."""


def _bundle_cache_dir() -> Path:
    """Каталог кэша загруженных бандлов Toolkit."""
    return Path.home() / ".cache" / "supertool" / "toolkit-bundles"


def _download_toolkit_bundle(version: str) -> Path:
    """Скачать бандл Toolkit с GitHub Releases и распаковать в кэш."""
    cache_dir = _bundle_cache_dir() / version
    marker = cache_dir / ".ready"
    if marker.is_file():
        return cache_dir

    cache_dir.mkdir(parents=True, exist_ok=True)
    zip_name = f"engineering-toolkit-{version}.zip"
    url = f"{GITHUB_RELEASES_URL}/toolkit-v{version}/{zip_name}"

    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
        tmp_path = Path(tmp.name)
        try:
            with urllib.request.urlopen(url) as response:
                shutil.copyfileobj(response, tmp)
        except Exception as exc:
            tmp_path.unlink(missing_ok=True)
            raise SupertoolSourceError(
                f"Не удалось скачать бандл Toolkit {version} с {url}: {exc}"
            ) from exc

    with zipfile.ZipFile(tmp_path, "r") as zf:
        zf.extractall(cache_dir)
    tmp_path.unlink(missing_ok=True)
    marker.touch()
    return cache_dir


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

    # Разработка из исходников не удалась — пробуем загрузить бандл с GitHub Releases.
    try:
        return _download_toolkit_bundle(TOOLKIT_BUNDLE_VERSION)
    except SupertoolSourceError:
        raise SupertoolSourceError(
            "Не найдены исходники Toolkit (core/ и adapters/opencode/). "
            "Укажите TOOLKIT_SOURCE или создайте релиз toolkit-v"
            f"{TOOLKIT_BUNDLE_VERSION} на GitHub Releases."
        )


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


def _collect_note_templates() -> dict[str, bytes]:
    """Собрать шаблоны заметок базы знаний для профиля."""
    return {
        f"{TOOLKIT_DIR}/templates/notes/{path.name}": path.read_bytes()
        for path in sorted(TEMPLATES_DIR.glob("*.md"))
    }


def _collect_agent_files(source_root: Path, target_dir: str, agent_mode: str) -> dict[str, bytes]:
    """Собрать определения агентов OpenCode из переносимых файлов Core."""
    core = source_root / "core"
    files: dict[str, bytes] = {}

    for path in sorted((core / "agents").glob("*.md")):
        files[f"{target_dir}/agents/{path.name}"] = _render_opencode_agent(path, agent_mode)

    return files


def collect_managed_files(
    source_root: Path | None = None,
    profile: str | None = None,
) -> dict[str, bytes]:
    """Собрать управляемые файлы Toolkit для установки в Workspace."""
    root = source_root or find_source_root()
    adapter_dir, target_dir, config_name, agent_mode = _collect_adapter_settings(root)

    files = _collect_core_files(root, target_dir)

    profile_config = None
    if profile is not None:
        profile_config = get_profile(profile)
        agent_names = profile_config.agents
    else:
        agent_names = None

    if agent_names is None:
        # Все агенты по умолчанию (без профиля или профиль без ограничения).
        files.update(_collect_agent_files(root, target_dir, agent_mode))
    else:
        agent_dir = root / "core" / "agents"
        for name in agent_names:
            path = agent_dir / f"{name}.md"
            if not path.is_file():
                raise ValueError(f"Агент профиля не найден: {path}")
            files[f"{target_dir}/agents/{path.name}"] = _render_opencode_agent(path, agent_mode)

    files[f"{target_dir}/{config_name}"] = (adapter_dir / config_name).read_bytes()

    if profile_config is not None and profile_config.install_kb_templates:
        files.update(_collect_note_templates())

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
    profile: str | None = None
    vault: Path | None = None
    vault_created: list[str] = field(default_factory=list)
    written: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)


def _resolve_vault_path(
    workspace: Path,
    vault_path: Path | None,
    vault_name: str | None,
) -> Path:
    """Определить путь к Vault по явному пути или имени в Workspace."""
    if vault_path is not None:
        target = Path(vault_path).expanduser()
        return target.resolve()
    name = vault_name or DEFAULT_VAULT_NAME
    if not name or name in (".", "..") or Path(name).name != name:
        raise ValueError(f"Некорректное имя хранилища: {name}")
    return (workspace / name).resolve()


def _vault_ref(vault: Path, workspace: Path) -> str:
    """Сохранить путь Vault относительно Workspace, если он внутри него."""
    try:
        return vault.relative_to(workspace).as_posix()
    except ValueError:
        return str(vault)


def _resolve_stored_vault(workspace: Path, stored: str) -> Path:
    """Преобразовать путь Vault из манифеста в абсолютный."""
    path = Path(stored)
    if path.is_absolute():
        return path
    return (workspace / path).resolve()


def install(
    workspace: Path,
    source_root: Path | None = None,
    *,
    require_existing: bool = False,
    profile: str | None = None,
    vault_path: Path | None = None,
    vault_name: str | None = None,
) -> InstallResult:
    """Установить или обновить управляемые файлы Workspace."""
    workspace = Path(workspace).expanduser().resolve()
    old_manifest = load_manifest(workspace)
    if require_existing and old_manifest is None:
        raise SupertoolNotInstalledError(f"supertool не установлен в {workspace}")

    if require_existing:
        profile = old_manifest.get("profile") if old_manifest else None
    else:
        if profile is None:
            raise ValueError("Не указан профиль установки.")
        get_profile(profile)

    root = source_root or find_source_root()
    result = InstallResult(toolkit_version=__version__, workspace=workspace, profile=profile)
    stored_vault = old_manifest.get("vault") if old_manifest else None

    if profile is not None and get_profile(profile).init_vault:
        if require_existing:
            if isinstance(stored_vault, str) and stored_vault:
                result.vault = _resolve_stored_vault(workspace, stored_vault)
        else:
            target_vault = _resolve_vault_path(workspace, vault_path, vault_name)
            preset_dir = root / "presets" / "obsidian"
            vault_result = init_vault(target_vault, preset_dir=preset_dir)
            result.vault = vault_result.vault_path
            result.vault_created = vault_result.created

    old_files: dict[str, str] = dict(old_manifest.get("files", {})) if old_manifest else {}
    desired = collect_managed_files(root, profile)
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

    manifest: dict = {
        "toolkit_version": __version__,
        "supertool_version": __version__,
        "files": managed,
    }
    if profile is not None:
        manifest["profile"] = profile
    if result.vault is not None:
        manifest["vault"] = _vault_ref(result.vault, workspace)
    elif isinstance(stored_vault, str) and stored_vault:
        manifest["vault"] = stored_vault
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


@dataclass
class InstallStatus:
    """Состояние установки Toolkit в Workspace."""

    toolkit_version: str
    supertool_version: str | None
    profile: str | None
    vault: Path | None
    files: list[FileStatus]


def get_status(workspace: Path) -> InstallStatus | None:
    """Вернуть версию установленного Toolkit, профиль и состояния файлов."""
    workspace = Path(workspace).expanduser().resolve()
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

    vault = None
    stored_vault = manifest.get("vault")
    if isinstance(stored_vault, str) and stored_vault:
        vault = _resolve_stored_vault(workspace, stored_vault)

    return InstallStatus(
        toolkit_version=str(manifest.get("toolkit_version", "")),
        supertool_version=str(manifest.get("supertool_version", "")),
        profile=manifest.get("profile"),
        vault=vault,
        files=statuses,
    )
