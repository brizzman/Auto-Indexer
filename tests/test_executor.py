"""Tests for the SQLite executor."""

import pytest

from auto_indexer.analyzer import IndexAnalyzer, IndexRecommendation
from auto_indexer.executor import ExecutorError, SQLiteExecutor
from auto_indexer.parser import parse_query


@pytest.fixture
def executor(tmp_path):
    db_path = tmp_path / "test.db"
    exe = SQLiteExecutor(db_path)
    exe.initialize_sample()
    return exe


def test_initialize_sample_creates_tables(executor):
    tables = executor.tables()
    assert {"users", "orders", "products"}.issubset(set(tables))


def test_apply_creates_index(executor):
    rec = IndexRecommendation(table="users", columns=("email",), score=3)
    executed = executor.apply([rec])
    assert len(executed) == 1
    indexes = executor.existing_indexes()
    names = {idx["name"] for idx in indexes}
    assert "idx_users_email" in names


def test_apply_invalid_table_raises(executor):
    rec = IndexRecommendation(
        table="nonexistent", columns=("x",), score=1
    )
    with pytest.raises(ExecutorError):
        executor.apply([rec])


def test_end_to_end_recommendation_and_apply(executor):
    analyzer = IndexAnalyzer()
    analyzer.feed(parse_query("SELECT * FROM users WHERE email = 'a@b.c'"))
    recs = analyzer.recommendations()
    executed = executor.apply(recs)
    assert executed
    indexes = executor.existing_indexes()
    assert any(idx["name"] == "idx_users_email" for idx in indexes)