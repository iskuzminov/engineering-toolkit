"""Командная строка установщика Engineering Toolkit."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from supertool import __version__
from supertool.installer import (
    DEFAULT_VAULT_NAME,
    SupertoolNotInstalledError,
    SupertoolSourceError,
    get_status,
    install,
)
from supertool.profiles import PROFILE_NAMES
from toolkit_kb.errors import KnowledgeBaseError


def build_parser() -> argparse.ArgumentParser:
    """Собрать разбор аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="supertool",
        description="Установка и обновление Engineering Toolkit в Workspace.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    command_parsers: dict[str, argparse.ArgumentParser] = {}

    version_parser = commands.add_parser("version", help="показать версию установщика")
    command_parsers["version"] = version_parser

    help_parser = commands.add_parser("help", help="показать справку по командам")
    help_parser.add_argument(
        "topic",
        nargs="?",
        default=None,
        help="команда, для которой нужна справка",
    )
    command_parsers["help"] = help_parser

    bootstrap = commands.add_parser("bootstrap", help="установить Toolkit в Workspace")
    bootstrap.add_argument("profile", choices=PROFILE_NAMES, help="профиль Workspace")
    bootstrap.add_argument(
        "--workspace",
        default=".",
        help="путь к Workspace (по умолчанию текущий каталог)",
    )
    vault_group = bootstrap.add_mutually_exclusive_group()
    vault_group.add_argument(
        "--vault",
        default=None,
        help="путь к Vault (по умолчанию создаётся в Workspace)",
    )
    vault_group.add_argument(
        "--vault-name",
        default=None,
        help=f"имя Vault в Workspace (по умолчанию {DEFAULT_VAULT_NAME})",
    )
    command_parsers["bootstrap"] = bootstrap

    init = commands.add_parser("init", help="инициализировать новый каталог Toolkit")
    init.add_argument("workspace", help="путь к каталогу для инициализации")
    init.add_argument("profile", choices=PROFILE_NAMES, help="профиль Workspace")
    vault_group = init.add_mutually_exclusive_group()
    vault_group.add_argument(
        "--vault",
        default=None,
        help="путь к Vault (по умолчанию создаётся в Workspace)",
    )
    vault_group.add_argument(
        "--vault-name",
        default=None,
        help=f"имя Vault в Workspace (по умолчанию {DEFAULT_VAULT_NAME})",
    )
    command_parsers["init"] = init

    for name, help_text in (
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
        command_parsers[name] = command
    parser._command_parsers = command_parsers  # type: ignore[attr-defined]
    return parser


def _print_install_result(result) -> None:
    """Напечатать итог установки или обновления."""
    if result.profile:
        print(f"Профиль: {result.profile}")
    if result.written:
        print(f"Записано файлов: {len(result.written)}")
    if result.removed:
        print(f"Удалено устаревших файлов: {len(result.removed)}")
    if result.vault_created:
        print(f"Подготовлено файлов Vault: {len(result.vault_created)}")
    if result.vault is not None:
        print(f"Vault: {result.vault}")
    if result.conflicts:
        for rel_path in result.conflicts:
            print(f"Пропущен файл, изменённый пользователем: {rel_path}")
    print(f"supertool {result.toolkit_version}: {result.workspace}")


def main(argv: Sequence[str] | None = None) -> int:
    """Выполнить команду и вернуть код завершения."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "version":
        print(__version__)
        return 0
    if args.command == "help":
        if args.topic is None:
            parser.print_help()
            return 0
        command_parser = parser._command_parsers.get(args.topic)  # type: ignore[attr-defined]
        if command_parser is None:
            available = ", ".join(sorted(parser._command_parsers))  # type: ignore[attr-defined]
            print(f"Ошибка: неизвестная команда: {args.topic}. Доступные: {available}", file=sys.stderr)
            return 1
        command_parser.print_help()
        return 0

    try:
        if args.command in ("bootstrap", "init"):
            workspace = Path(args.workspace)
            result = install(
                workspace,
                profile=args.profile,
                vault_path=Path(args.vault) if args.vault else None,
                vault_name=args.vault_name,
            )
            _print_install_result(result)
            return 0
        if args.command == "update":
            result = install(Path(args.workspace), require_existing=True)
            _print_install_result(result)
            return 0
        if args.command == "status":
            workspace = Path(args.workspace)
            status = get_status(workspace)
            if status is None:
                print(f"supertool не установлен в {workspace.resolve()}")
                return 1
            print(f"Версия Toolkit: {status.toolkit_version}")
            print(f"Версия supertool: {status.supertool_version}")
            if status.profile:
                print(f"Профиль: {status.profile}")
            if status.vault is not None:
                print(f"Vault: {status.vault}")
            for item in status.files:
                print(f"{item.state:9} {item.path}")
            return 0
    except (SupertoolNotInstalledError, SupertoolSourceError, KnowledgeBaseError, ValueError, OSError) as exc:
        print(f"Ошибка: {exc}")
        return 1
    raise AssertionError(f"Неизвестная команда: {args.command}")
