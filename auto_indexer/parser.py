"""SQL query parser.

The parser extracts structural information from SQL SELECT statements:
tables referenced, columns used in WHERE predicates, JOIN keys,
ORDER BY and GROUP BY columns. The implementation is intentionally
lightweight and relies on regular expressions — it is sufficient for
the subset of SQL typically produced by application workloads.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


@dataclass
class ParsedQuery:
    """Result of parsing a single SQL statement."""

    raw_sql: str
    tables: List[str] = field(default_factory=list)
    where_columns: List[Tuple[Optional[str], str]] = field(default_factory=list)
    join_columns: List[Tuple[Optional[str], str]] = field(default_factory=list)
    order_by_columns: List[Tuple[Optional[str], str]] = field(default_factory=list)
    group_by_columns: List[Tuple[Optional[str], str]] = field(default_factory=list)


class SQLParseError(ValueError):
    """Raised when a query cannot be parsed."""


# Patterns are case-insensitive and tolerate whitespace variations.
_TABLE_FROM_RE = re.compile(r"\bFROM\s+([A-Za-z_][\w]*)", re.IGNORECASE)
_TABLE_JOIN_RE = re.compile(
    r"\bJOIN\s+([A-Za-z_][\w]*)\s+(?:AS\s+[A-Za-z_][\w]*\s+)?ON\s+([^\s,;]+)\s*=\s*([^\s,;]+)",
    re.IGNORECASE,
)
_WHERE_COL_RE = re.compile(
    r"\bWHERE\b(.*?)(?:\bGROUP\b|\bORDER\b|\bLIMIT\b|\bHAVING\b|$)",
    re.IGNORECASE | re.DOTALL,
)
_PREDICATE_COL_RE = re.compile(
    r"([A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)?)\s*(?:=|<|>|<=|>=|<>|!=|LIKE|IN|BETWEEN)",
    re.IGNORECASE,
)
_ORDER_BY_RE = re.compile(
    r"\bORDER\s+BY\s+([A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)?(?:\s*(?:,\s*[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)?)*)*)",
    re.IGNORECASE,
)
_GROUP_BY_RE = re.compile(
    r"\bGROUP\s+BY\s+([A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)?(?:\s*(?:,\s*[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)?)*)*)",
    re.IGNORECASE,
)


def _split_column(token: str) -> Tuple[Optional[str], str]:
    """Split a possibly qualified column reference into (table, column)."""
    token = token.strip()
    if "." in token:
        table, column = token.split(".", 1)
        return table.strip(), column.strip()
    return None, token.strip()


def _extract_column_list(match: re.Match) -> List[Tuple[Optional[str], str]]:
    """Parse a comma-separated list of column references."""
    if not match:
        return []
    return [_split_column(part) for part in match.group(1).split(",")]


def parse_query(sql: str) -> ParsedQuery:
    """Parse a single SQL statement and return structured metadata.

    Args:
        sql: SQL query text. Only SELECT statements are supported.

    Returns:
        ParsedQuery with populated tables and column references.

    Raises:
        SQLParseError: if the query is empty or not a SELECT.
    """
    if not sql or not sql.strip():
        raise SQLParseError("Empty query")

    cleaned = sql.strip().rstrip(";")
    if not re.match(r"\s*SELECT\b", cleaned, re.IGNORECASE):
        raise SQLParseError("Only SELECT statements are supported")

    result = ParsedQuery(raw_sql=cleaned)

    from_match = _TABLE_FROM_RE.search(cleaned)
    if from_match:
        result.tables.append(from_match.group(1).lower())

    for join_match in _TABLE_JOIN_RE.finditer(cleaned):
        table = join_match.group(1).lower()
        if table not in result.tables:
            result.tables.append(table)
        left_table, left_col = _split_column(join_match.group(2))
        right_table, right_col = _split_column(join_match.group(3))
        result.join_columns.append((left_table, left_col))
        result.join_columns.append((right_table, right_col))

    where_match = _WHERE_COL_RE.search(cleaned)
    if where_match:
        where_clause = where_match.group(1)
        for pred_match in _PREDICATE_COL_RE.finditer(where_clause):
            table, column = _split_column(pred_match.group(1))
            if column.upper() not in {"AND", "OR", "NOT", "NULL", "TRUE", "FALSE"}:
                result.where_columns.append((table, column))

    result.order_by_columns = _extract_column_list(_ORDER_BY_RE.search(cleaned))
    result.group_by_columns = _extract_column_list(_GROUP_BY_RE.search(cleaned))

    return result


def parse_queries(sql_text: str) -> List[ParsedQuery]:
    """Parse a text containing one or more SQL statements separated by ';'.

    Empty statements are silently skipped.
    """
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]
    return [parse_query(statement) for statement in statements]
