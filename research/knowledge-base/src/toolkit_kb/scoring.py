"""Расчёт тематического интереса: Hot, Recent, Stable Interest."""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from toolkit_kb.errors import KnowledgeBaseError
from toolkit_kb.storage import connect


class ScoringError(KnowledgeBaseError):
    """Ошибка расчёта скорринга."""


def _parse_iso(value: str) -> date:
    """Распарсить ISO-дату."""
    if isinstance(value, datetime):
        return value.date()
    return date.fromisoformat(value[:10])


def record_signal(
    db_path: Path,
    *,
    artifact_id: str,
    topic_id: str,
    kind: str,
    strength: float = 1.0,
    occurred_at: str | None = None,
) -> None:
    """Записать сигнал интереса в таблицу interest_signals.

    Также обеспечивает запись связи artefact→тема в artifact_topics,
    если её ещё нет.
    """
    from toolkit_kb.storage import DB_FILENAME

    if occurred_at is None:
        occurred_at = date.today().isoformat()

    connection = connect(db_path)
    try:
        # Убедиться, что связь artefact→тема существует.
        existing = connection.execute(
            "SELECT 1 FROM artifact_topics WHERE artifact_id = ? AND topic_id = ?",
            (artifact_id, topic_id),
        ).fetchone()
        if existing is None:
            connection.execute(
                """
                INSERT INTO artifact_topics (artifact_id, topic_id, relevance, method, review_status, assigned_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (artifact_id, topic_id, 1.0, "automatic", "proposed", occurred_at),
            )

        connection.execute(
            """
            INSERT INTO interest_signals (id, artifact_id, kind, strength, occurred_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                f"{artifact_id}-{topic_id}-{kind}-{occurred_at}",
                artifact_id,
                kind,
                strength,
                occurred_at,
            ),
        )
        connection.commit()
    finally:
        connection.close()


def _signals_by_topic(
    db_path: Path,
    topic_id: str,
    horizon_days: int,
    reference_date: date,
) -> list[dict[str, Any]]:
    """Получить сигналы по теме за горизонт."""
    connection = connect(db_path)
    try:
        cutoff = reference_date - timedelta(days=horizon_days)
        rows = connection.execute(
            """
            SELECT isg.id, isg.artifact_id, isg.kind, isg.strength, isg.occurred_at,
                   at.relevance, at.method
            FROM interest_signals isg
            JOIN artifact_topics at ON at.artifact_id = isg.artifact_id
            WHERE at.topic_id = ? AND date(isg.occurred_at) >= date(?)
            """,
            (topic_id, cutoff.isoformat()),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def compute_topic_interest(
    db_path: Path,
    topic_id: str,
    *,
    reference_date: str | None = None,
    hot_days: int = 7,
    recent_days: int = 30,
    stable_days: int = 90,
    half_life_days: float = 14.0,
) -> dict[str, float]:
    """Расчёт интереса к теме: Hot, Recent, Stable.

    Hot — недавняя активность (7 дней), Recent — месяц, Stable — квартал.
    Учитывается затухание сигналов с полураспадом half_life_days.
    """
    if reference_date is None:
        ref_date = date.today()
    else:
        ref_date = _parse_iso(reference_date)

    result: dict[str, float] = {"hot": 0.0, "recent": 0.0, "stable": 0.0}

    for horizon_key, horizon_days in (
        ("hot", hot_days),
        ("recent", recent_days),
        ("stable", stable_days),
    ):
        signals = _signals_by_topic(db_path, topic_id, horizon_days, ref_date)
        total = 0.0
        for signal in signals:
            occurred = _parse_iso(signal["occurred_at"])
            age_days = (ref_date - occurred).days
            decay = math.pow(0.5, age_days / half_life_days)
            strength = float(signal["strength"] or 1.0)
            relevance = float(signal["relevance"] or 1.0)
            total += strength * relevance * decay
        result[horizon_key] = round(total, 4)

    return result


def compute_all_topics_interest(
    db_path: Path,
    *,
    reference_date: str | None = None,
    hot_days: int = 7,
    recent_days: int = 30,
    stable_days: int = 90,
    half_life_days: float = 14.0,
) -> dict[str, dict[str, float]]:
    """Расчёт интереса для всех тем таксономии."""
    connection = connect(db_path)
    try:
        rows = connection.execute("SELECT DISTINCT topic_id FROM artifact_topics").fetchall()
        topic_ids = [row["topic_id"] for row in rows]
    finally:
        connection.close()

    return {
        topic_id: compute_topic_interest(
            db_path,
            topic_id,
            reference_date=reference_date,
            hot_days=hot_days,
            recent_days=recent_days,
            stable_days=stable_days,
            half_life_days=half_life_days,
        )
        for topic_id in topic_ids
    }


def interest_level(
    hot: float,
    recent: float,
    stable: float,
) -> str:
    """Определить уровень интереса: hot / recent / stable / inactive."""
    if hot > 0:
        return "hot"
    if recent > 0:
        return "recent"
    if stable > 0:
        return "stable"
    return "inactive"
