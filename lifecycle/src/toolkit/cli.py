"""Командная строка установщика Engineering Toolkit."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from toolkit import __version__
from toolkit.installer import (
    ToolkitNotInstalledError,
    ToolkitSourceError,
    get_status,
    install,
)


def build_parser() -> argparse.ArgumentParser:
    """Собрать разбор аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="toolkit",
        description="Установка и обновление Engineering Toolkit в Workspace.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("version", help="показать версию установщика")

    for name, help_text in (
        ("bootstrap", "установить Toolkit в Workspace"),
        ("update", "обновить управляемые файлы в Workspace"),
        ("status", "показать состояние установки"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument(
            "workspace",
            nargs="?",
            default=".",
            help="путь к Workspace (по умолчанию текущий каталог)",
        )
    return parser


def _print_install_result(result) -> None:
    """Напечатать итог установки или обновления."""
    workspace = result.workspace
    if result.written:
        print(f"Записано файлов: {len(result.written)}")
    if result.removed:
        print(f"Удалено устаревших файлов: {len(result.removed)}")
    if result.conflicts:
        for rel_path in result.conflicts:
            print(f"Пропущен файл, изменённый пользователем: {rel_path}")
    print(f"Toolkit {result.toolkit_version}: {workspace}")


def main(argv: Sequence[str] | None = None) -> int:
    """Выполнить команду и вернуть код завершения."""
    args = build_parser().parse_args(argv)
    if args.command == "version":
        print(__version__)
        return 0

    workspace = Path(args.workspace)
    try:
        if args.command == "bootstrap":
            result = install(workspace)
            _print_install_result(result)
            return 0
        if args.command == "update":
            result = install(workspace, require_existing=True)
            _print_install_result(result)
            return 0
        if args.command == "status":
            status = get_status(workspace)
            if status is None:
                print(f"Toolkit не установлен в {workspace.resolve()}")
                return 1
            toolkit_version, files = status
            print(f"Версия Toolkit: {toolkit_version}")
            for item in files:
                print(f"{item.state:9} {item.path}")
            return 0
    except (ToolkitNotInstalledError, ToolkitSourceError, ValueError) as exc:
        print(f"Ошибка: {exc}")
        return 1
    raise AssertionError(f"Неизвестная команда: {args.command}")
