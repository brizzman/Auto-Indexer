"""Tests for the index analyzer."""

from auto_indexer.analyzer import IndexAnalyzer
from auto_indexer.parser import parse_query


def test_equality_predicate_scores_highest():
    analyzer = IndexAnalyzer()
    analyzer.feed(parse_query("SELECT * FROM users WHERE email = 'a@b.c'"))
    analyzer.feed(parse_query("SELECT * FROM users WHERE email = 'x@y.z'"))
    recs = analyzer.recommendations()
    assert recs[0].table == "users"
    assert recs[0].columns == ("email",)
    # Two equality predicates => score = 2 * WEIGHT_EQUALITY = 6
    assert recs[0].score == 6


def test_join_columns_are_recommended():
    analyzer = IndexAnalyzer()
    analyzer.feed(
        parse_query(
            "SELECT * FROM orders "
            "JOIN users ON orders.user_id = users.id"
        )
    )
    recs = {(r.table, r.columns) for r in analyzer.recommendations()}
    assert ("orders", ("user_id",)) in recs
    assert ("users", ("id",)) in recs


def test_min_score_filter():
    analyzer = IndexAnalyzer()
    analyzer.feed(parse_query("SELECT * FROM users ORDER BY created_at"))
    assert analyzer.recommendations(min_score=1)
    assert analyzer.recommendations(min_score=5) == []


def test_reset_clears_state():
    analyzer = IndexAnalyzer()
    analyzer.feed(parse_query("SELECT * FROM users WHERE id = 1"))
    analyzer.reset()
    assert analyzer.recommendations() == []


def test_recommendation_ddl_format():
    analyzer = IndexAnalyzer()
    analyzer.feed(parse_query("SELECT * FROM users WHERE email = 'a@b.c'"))
    rec = analyzer.recommendations()[0]
    assert rec.ddl.startswith("CREATE INDEX IF NOT EXISTS idx_users_email")
    assert rec.name == "idx_users_email"