"""Тесты модуля расчёта скорринга toolkit_kb.scoring."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pytest

from toolkit_kb.scoring import (
    compute_all_topics_interest,
    compute_topic_interest,
    interest_level,
    record_signal,
)
from toolkit_kb.storage import DB_FILENAME, init_storage
from toolkit_kb.taxonomy import load_taxonomy


def _init_db(tmp_path: Path) -> Path:
    db_path = tmp_path / ".kb" / DB_FILENAME
    taxonomy = load_taxonomy()
    init_storage(db_path, taxonomy.topics)
    return db_path


def _add_signal(db_path: Path, artifact_id: str, topic_id: str, kind: str, days_ago: int):
    occurred = (date.today() - timedelta(days=days_ago)).isoformat()
    record_signal(
        db_path,
        artifact_id=artifact_id,
        topic_id=topic_id,
        kind=kind,
        occurred_at=occurred,
    )


def test_record_signal_and_compute_hot(tmp_path):
    db_path = _init_db(tmp_path)
    today = date.today().isoformat()

    _add_signal(db_path, "art-1", "spring-framework", "created", days_ago=1)
    _add_signal(db_path, "art-2", "spring-framework", "created", days_ago=2)

    scores = compute_topic_interest(db_path, "spring-framework", reference_date=today)
    assert scores["hot"] > 0
    assert scores["recent"] >= scores["hot"]


def test_signal_outside_horizon_not_counted(tmp_path):
    db_path = _init_db(tmp_path)
    today = date.today().isoformat()

    # Сигнал старше 90 дней не должен попасть даже в stable.
    _add_signal(db_path, "art-1", "grpc", "created", days_ago=120)

    scores = compute_topic_interest(db_path, "grpc", reference_date=today)
    assert scores["hot"] == 0.0
    assert scores["recent"] == 0.0
    assert scores["stable"] == 0.0


def test_interest_level_hot():
    assert interest_level(5.0, 0.0, 0.0) == "hot"


def test_interest_level_recent():
    assert interest_level(0.0, 3.0, 0.0) == "recent"


def test_interest_level_stable():
    assert interest_level(0.0, 0.0, 2.0) == "stable"


def test_interest_level_inactive():
    assert interest_level(0.0, 0.0, 0.0) == "inactive"


def test_compute_all_topics(tmp_path):
    db_path = _init_db(tmp_path)
    today = date.today().isoformat()

    _add_signal(db_path, "art-1", "spring-framework", "created", days_ago=3)

    all_scores = compute_all_topics_interest(db_path, reference_date=today)
    assert "spring-framework" in all_scores
    assert all_scores["spring-framework"]["hot"] > 0
