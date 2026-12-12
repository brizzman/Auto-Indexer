"""Index recommendation engine.

The analyzer consumes parsed queries and produces a ranked list of index
recommendations. The scoring model considers:

- Columns used in equality predicates (WHERE col = ...) receive the highest
  weight because they benefit most from B-tree indexes.
- Columns used in JOIN conditions receive a high weight.
- Columns used in ORDER BY / GROUP BY receive a moderate weight.

Recommendations are grouped by (table, column tuple) and deduplicated.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from .parser import ParsedQuery


# Weights are chosen empirically to reflect typical query optimizer behaviour.
WEIGHT_EQUALITY = 3
WEIGHT_JOIN = 2
WEIGHT_ORDER = 1
WEIGHT_GROUP = 1


@dataclass
class IndexRecommendation:
    """A single proposed index."""

    table: str
    columns: Tuple[str, ...]
    score: int
    reasons: List[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        """Generate a deterministic index name."""
        cols = "_".join(self.columns)
        return f"idx_{self.table}_{cols}"

    @property
    def ddl(self) -> str:
        """Return the CREATE INDEX statement."""
        cols = ", ".join(self.columns)
        return f"CREATE INDEX IF NOT EXISTS {self.name} ON {self.table} ({cols});"


class IndexAnalyzer:
    """Aggregates query statistics and produces index recommendations."""

    def __init__(self) -> None:
        self._scores: Dict[Tuple[str, Tuple[str, ...]], int] = {}
        self._reasons: Dict[Tuple[str, Tuple[str, ...]], List[str]] = {}

    def feed(self, parsed: ParsedQuery) -> None:
        """Register a parsed query and update internal statistics."""
        for table, column in parsed.where_columns:
            resolved_table = self._resolve_table(table, parsed.tables)
            if resolved_table is None:
                continue
            key = (resolved_table, (column,))
            self._scores[key] = self._scores.get(key, 0) + WEIGHT_EQUALITY
            self._reasons.setdefault(key, []).append("WHERE predicate")

        for table, column in parsed.join_columns:
            resolved_table = self._resolve_table(table, parsed.tables)
            if resolved_table is None:
                continue
            key = (resolved_table, (column,))
            self._scores[key] = self._scores.get(key, 0) + WEIGHT_JOIN
            self._reasons.setdefault(key, []).append("JOIN key")

        for table, column in parsed.order_by_columns:
            resolved_table = self._resolve_table(table, parsed.tables)
            if resolved_table is None:
                continue
            key = (resolved_table, (column,))
            self._scores[key] = self._scores.get(key, 0) + WEIGHT_ORDER
            self._reasons.setdefault(key, []).append("ORDER BY")

        for table, column in parsed.group_by_columns:
            resolved_table = self._resolve_table(table, parsed.tables)
            if resolved_table is None:
                continue
            key = (resolved_table, (column,))
            self._scores[key] = self._scores.get(key, 0) + WEIGHT_GROUP
            self._reasons.setdefault(key, []).append("GROUP BY")

    def feed_many(self, queries: List[ParsedQuery]) -> None:
        """Feed multiple parsed queries."""
        for query in queries:
            self.feed(query)

    def recommendations(self, min_score: int = 1) -> List[IndexRecommendation]:
        """Return recommendations sorted by descending score."""
        items = [
            IndexRecommendation(
                table=table,
                columns=columns,
                score=score,
                reasons=list(dict.fromkeys(self._reasons.get((table, columns), []))),
            )
            for (table, columns), score in self._scores.items()
            if score >= min_score
        ]
        items.sort(key=lambda r: (-r.score, r.table, r.columns))
        return items

    def reset(self) -> None:
        """Clear accumulated statistics."""
        self._scores.clear()
        self._reasons.clear()

    @staticmethod
    def _resolve_table(table: str | None, known_tables: List[str]) -> str | None:
        """Resolve a possibly-aliased table reference to a known table name."""
        if table is None:
            return known_tables[0] if known_tables else None
        normalized = table.lower()
        if normalized in known_tables:
            return normalized
        for known in known_tables:
            if known.startswith(normalized) or normalized.startswith(known):
                return known
        return None
