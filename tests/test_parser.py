"""Tests for the SQL parser."""

import pytest

from auto_indexer.parser import SQLParseError, parse_queries, parse_query


def test_parse_simple_where():
    parsed = parse_query("SELECT * FROM users WHERE email = 'a@b.c'")
    assert parsed.tables == ["users"]
    assert ("users", "email") in parsed.where_columns or (None, "email") in parsed.where_columns


def test_parse_join():
    sql = (
        "SELECT * FROM orders "
        "JOIN users ON orders.user_id = users.id "
        "WHERE orders.status = 'paid'"
    )
    parsed = parse_query(sql)
    assert set(parsed.tables) == {"orders", "users"}
    join_cols = {col for _, col in parsed.join_columns}
    assert {"user_id", "id"}.issubset(join_cols)


def test_parse_order_and_group():
    sql = "SELECT country, COUNT(*) FROM users GROUP BY country ORDER BY country"
    parsed = parse_query(sql)
    assert parsed.group_by_columns == [(None, "country")]
    assert parsed.order_by_columns == [(None, "country")]


def test_parse_multiple_queries():
    sql = (
        "SELECT * FROM users WHERE id = 1; "
        "SELECT * FROM orders WHERE status = 'new'"
    )
    parsed = parse_queries(sql)
    assert len(parsed) == 2
    assert parsed[0].tables == ["users"]
    assert parsed[1].tables == ["orders"]


def test_parse_rejects_empty():
    with pytest.raises(SQLParseError):
        parse_query("")


def test_parse_rejects_non_select():
    with pytest.raises(SQLParseError):
        parse_query("INSERT INTO users (id) VALUES (1)")