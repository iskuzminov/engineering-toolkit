"""Командная строка для работы с базой знаний: таксономия, скорринг, артефакты."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from toolkit_kb.artifact import ensure_taxonomy_topics, append_taxonomy_topics
from toolkit_kb.errors import KnowledgeBaseError
from toolkit_kb.scoring import compute_all_topics_interest, interest_level
from toolkit_kb.storage import (
    DB_FILENAME,
    connect,
    ensure_compatible_schema,
    get_schema_version,
    init_storage,
)
from toolkit_kb.taxonomy import load_taxonomy


def _default_vault() -> Path:
    """Путь к Vault по умолчанию."""
    return Path.cwd() / ".kbv"


def _default_db(vault_path: Path) -> Path:
    """Путь к базе знаний по умолчанию."""
    return vault_path / ".kb" / DB_FILENAME


def _require_db(db_path: Path) -> None:
    """Проверить, что база знаний существует и совместима."""
    if not db_path.is_file():
        print(f"Ошибка: база знаний не найдена: {db_path}", file=sys.stderr)
        sys.exit(1)
    try:
        ensure_compatible_schema(db_path)
    except Exception as exc:  # noqa: BLE001
        print(f"Ошибка: несовместимая база знаний: {exc}", file=sys.stderr)
        sys.exit(1)


def cmd_taxonomy_add(args: argparse.Namespace) -> int:
    """Добавить темы в таксономию."""
    vault_path = Path(args.vault)
    taxonomy_path = vault_path / ".kb" / "taxonomy.yaml"

    new_topics: list[tuple[str, str]] = []
    for item in args.topic:
        if "|" not in item:
            print(f"Ошибка: формат темы 'id|имя', получено: {item}", file=sys.stderr)
            return 1
        topic_id, topic_name = item.split("|", 1)
        topic_id = topic_id.strip()
        topic_name = topic_name.strip()
        if not topic_id or not topic_name:
            print(f"Ошибка: пустой id или имя в теме: {item}", file=sys.stderr)
            return 1
        new_topics.append((topic_id, topic_name))

    missing = ensure_taxonomy_topics(taxonomy_path, new_topics)
    if not missing:
        print("Все указанные темы уже существуют в таксономии.")
        return 0

    append_taxonomy_topics(taxonomy_path, missing)
    print(f"Добавлено тем: {len(missing)}")
    for topic_id, topic_name in missing:
        print(f"  {topic_id} — {topic_name} (candidate)")
    return 0


def cmd_taxonomy_list(args: argparse.Namespace) -> int:
    """Список тем таксономии."""
    vault_path = Path(args.vault)
    taxonomy_path = vault_path / ".kb" / "taxonomy.yaml"
    taxonomy = load_taxonomy(taxonomy_path)

    for topic in taxonomy.topics:
        parent = f" (parent: {topic.parent_id})" if topic.parent_id else ""
        print(f"{topic.id} | {topic.name} | {topic.status}{parent}")
    return 0


def cmd_scoring(args: argparse.Namespace) -> int:
    """Расчёт и вывод скорринга по темам."""
    vault_path = Path(args.vault)
    db_path = Path(args.db) if args.db else _default_db(vault_path)
    _require_db(db_path)

    reference_date = args.date
    results = compute_all_topics_interest(
        db_path,
        reference_date=reference_date,
        hot_days=args.hot_days,
        recent_days=args.recent_days,
        stable_days=args.stable_days,
        half_life_days=args.half_life,
    )

    if not results:
        print("Нет тем с сигналами интереса.")
        return 0

    print(f"{'Тема':40} {'Hot':>8} {'Recent':>8} {'Stable':>8} Уровень")
    print("-" * 80)
    for topic_id, scores in sorted(results.items()):
        level = interest_level(scores["hot"], scores["recent"], scores["stable"])
        print(
            f"{topic_id:40} {scores['hot']:>8.3f} {scores['recent']:>8.3f} "
            f"{scores['stable']:>8.3f} {level}"
        )
    return 0


def cmd_artifact_list(args: argparse.Namespace) -> int:
    """Список артефактов из БД."""
    vault_path = Path(args.vault)
    db_path = Path(args.db) if args.db else _default_db(vault_path)
    _require_db(db_path)

    connection = connect(db_path)
    try:
        rows = connection.execute(
            """
            SELECT a.id, a.type, a.title, a.url, a.created, a.updated
            FROM artifacts a
            ORDER BY a.created DESC
            LIMIT ?
            """,
            (args.limit,),
        ).fetchall()
    finally:
        connection.close()

    if not rows:
        print("Артефакты не найдены.")
        return 0

    print(f"{'ID':30} {'Тип':10} {'Заголовок':40} {'Источник'}")
    print("-" * 100)
    for row in rows:
        print(f"{row['id']:30} {row['type']:10} {row['title'][:40]:40} {row['url']}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    """Статус базы знаний."""
    vault_path = Path(args.vault)
    db_path = Path(args.db) if args.db else _default_db(vault_path)

    if not db_path.is_file():
        print(f"База знаний не найдена: {db_path}")
        return 1

    version = get_schema_version(db_path)
    connection = connect(db_path)
    try:
        artifact_count = connection.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0]
        topic_count = connection.execute("SELECT COUNT(*) FROM topics").fetchone()[0]
        signal_count = connection.execute("SELECT COUNT(*) FROM interest_signals").fetchone()[0]
    finally:
        connection.close()

    print(f"База знаний: {db_path}")
    print(f"Версия схемы: {version}")
    print(f"Тем таксономии: {topic_count}")
    print(f"Артефактов: {artifact_count}")
    print(f"Сигналов интереса: {signal_count}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Собрать парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="toolkit-kb",
        description="Управление базой знаний: таксономия, скорринг, артефакты.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # Общие аргументы vault/db.
    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--vault", default=None, help="путь к Vault (по умолчанию .kbv в текущем каталоге)")
        p.add_argument("--db", default=None, help="путь к kb.sqlite3 (по умолчанию <vault>/.kb/kb.sqlite3)")

    # taxonomy add
    p = sub.add_parser("taxonomy-add", help="добавить темы в таксономию")
    add_common(p)
    p.add_argument("topic", nargs="+", help="тема в формате id|имя (например, grpc|gRPC)")
    p.set_defaults(func=cmd_taxonomy_add)

    # taxonomy list
    p = sub.add_parser("taxonomy-list", help="список тем таксономии")
    add_common(p)
    p.set_defaults(func=cmd_taxonomy_list)

    # scoring
    p = sub.add_parser("scoring", help="расчёт интереса по темам")
    add_common(p)
    p.add_argument("--date", default=None, help="базовая дата (ISO YYYY-MM-DD, по умолчанию сегодня)")
    p.add_argument("--hot-days", type=int, default=7, help="горизонт Hot (дни)")
    p.add_argument("--recent-days", type=int, default=30, help="горизонт Recent (дни)")
    p.add_argument("--stable-days", type=int, default=90, help="горизонт Stable (дни)")
    p.add_argument("--half-life", type=float, default=14.0, help="полураспад сигналов (дни)")
    p.set_defaults(func=cmd_scoring)

    # artifact list
    p = sub.add_parser("artifact-list", help="список артефактов из БД")
    add_common(p)
    p.add_argument("--limit", type=int, default=50, help="максимальное число записей")
    p.set_defaults(func=cmd_artifact_list)

    # status
    p = sub.add_parser("status", help="статус базы знаний")
    add_common(p)
    p.set_defaults(func=cmd_status)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Точка входа CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.vault is None:
        args.vault = str(_default_vault())

    try:
        return args.func(args)
    except KnowledgeBaseError as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(f"Ошибка: файл не найден: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
