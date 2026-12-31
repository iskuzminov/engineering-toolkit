"""Инициализация и проверка структуры Obsidian Vault базы знаний."""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from toolkit_kb.errors import VaultError
from toolkit_kb.storage import (
    DB_FILENAME,
    connect,
    ensure_compatible_schema,
    init_storage,
)
from toolkit_kb.taxonomy import (
    BUILTIN_TAXONOMY_PATH,
    RESOURCES_DIR,
    TAXONOMY_FILENAME,
    load_taxonomy,
)

SERVICE_DIR = ".kb"
OBSIDIAN_DIR = ".obsidian"
FONTS_DIR = "fonts"
CONTENT_DIRS = (
    "Books",
    "Researches",
    "Articles",
    "Links",
    "Tools",
    "Devs",
    "Notes",
)


@dataclass
class VaultInitResult:
    """Результат инициализации Vault."""

    vault_path: Path
    created: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)


def init_vault(vault_path: Path, preset_dir: Path | None = None) -> VaultInitResult:
    """Создать отсутствующие части Vault, не изменяя существующие файлы."""
    vault_path = Path(vault_path).expanduser().resolve()
    if vault_path.exists() and not vault_path.is_dir():
        raise VaultError(f"Vault должен быть каталогом: {vault_path}")

    result = VaultInitResult(vault_path=vault_path)
    vault_path.mkdir(parents=True, exist_ok=True)

    for name in CONTENT_DIRS:
        _ensure_dir(vault_path / name, vault_path, result)

    service_dir = vault_path / SERVICE_DIR
    _ensure_dir(service_dir, vault_path, result)

    taxonomy_path = service_dir / TAXONOMY_FILENAME
    if taxonomy_path.exists():
        result.kept.append(taxonomy_path.relative_to(vault_path).as_posix())
    else:
        shutil.copy2(BUILTIN_TAXONOMY_PATH, taxonomy_path)
        result.created.append(taxonomy_path.relative_to(vault_path).as_posix())
    taxonomy = load_taxonomy(taxonomy_path)

    db_path = service_dir / DB_FILENAME
    if db_path.exists():
        result.kept.append(db_path.relative_to(vault_path).as_posix())
        ensure_compatible_schema(db_path)
        connection = connect(db_path)
        try:
            connection.execute("SELECT 1 FROM topics LIMIT 1").fetchone()
        except Exception as exc:
            raise VaultError(f"Повреждена база знаний: {db_path}") from exc
        finally:
            connection.close()
    else:
        init_storage(db_path, taxonomy.topics)
        result.created.append(db_path.relative_to(vault_path).as_posix())

    if preset_dir is not None:
        _install_preset(Path(preset_dir), vault_path, result)

    return result


def _ensure_dir(path: Path, vault_path: Path, result: VaultInitResult) -> None:
    """Создать каталог, если его ещё нет."""
    rel = path.relative_to(vault_path).as_posix()
    if path.exists():
        if not path.is_dir():
            raise VaultError(f"Ожидался каталог, но найден файл: {path}")
        result.kept.append(rel)
        return
    path.mkdir(parents=True, exist_ok=True)
    result.created.append(rel)


def _install_preset(preset_dir: Path, vault_path: Path, result: VaultInitResult) -> None:
    """Скопировать отсутствующие файлы пресета Obsidian и шрифты в Vault."""
    obsidian_source = preset_dir / "obsidian"
    if obsidian_source.is_dir():
        _copy_missing_tree(obsidian_source, vault_path / OBSIDIAN_DIR, vault_path, result)

    fonts_source = preset_dir / "fonts"
    if fonts_source.is_dir():
        _copy_missing_tree(fonts_source, vault_path / SERVICE_DIR / FONTS_DIR, vault_path, result)


def _copy_missing_tree(source: Path, target: Path, vault_path: Path, result: VaultInitResult) -> None:
    """Скопировать файлы дерева, пропуская уже существующие."""
    for src in sorted(source.rglob("*")):
        if not src.is_file():
            continue
        rel_in_tree = src.relative_to(source)
        dst = target / rel_in_tree
        rel = dst.relative_to(vault_path).as_posix()
        if dst.exists():
            result.kept.append(rel)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        result.created.append(rel)


def vault_resource_dir() -> Path:
    """Вернуть каталог ресурсов пакета базы знаний."""
    return RESOURCES_DIR
