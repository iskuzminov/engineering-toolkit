"""Командная строка установщика Engineering Toolkit."""

import argparse
from collections.abc import Sequence

from toolkit import __version__


def build_parser() -> argparse.ArgumentParser:
    """Собрать разбор аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="toolkit",
        description="Установка и обновление Engineering Toolkit в Workspace.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("version", help="показать версию установщика")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Выполнить команду и вернуть код завершения."""
    args = build_parser().parse_args(argv)
    if args.command == "version":
        print(__version__)
        return 0
    raise AssertionError(f"Неизвестная команда: {args.command}")
