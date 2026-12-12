"""Command-line interface for Auto Indexer."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analyzer import IndexAnalyzer
from .executor import SQLiteExecutor
from .parser import SQLParseError, parse_queries
from .storage import RecommendationStore


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="auto_indexer",
        description="Analyze SQL workload and propose database indexes.",
    )
    parser.add_argument("--db", required=True, help="Path to the SQLite database")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--query", help="Single SQL query to analyze")
    group.add_argument("--queries", help="Path to a file with SQL queries")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply recommended indexes to the database",
    )
    parser.add_argument(
        "--init-sample",
        action="store_true",
        help="Create a sample schema in the database before analysis",
    )
    parser.add_argument(
        "--save",
        help="Optional path to persist recommendations as JSON",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    executor = SQLiteExecutor(args.db)
    if args.init_sample:
        executor.initialize_sample()

    if args.queries:
        sql_text = Path(args.queries).read_text(encoding="utf-8")
    else:
        sql_text = args.query

    try:
        parsed = parse_queries(sql_text)
    except SQLParseError as exc:
        print(f"Parse error: {exc}", file=sys.stderr)
        return 2

    analyzer = IndexAnalyzer()
    analyzer.feed_many(parsed)
    recommendations = analyzer.recommendations()

    if not recommendations:
        print("No index recommendations produced.")
        return 0

    for rec in recommendations:
        reasons = ", ".join(rec.reasons)
        print(f"[score={rec.score}] {rec.ddl}  # {reasons}")

    if args.save:
        RecommendationStore(args.save).save(recommendations)
        print(f"Recommendations saved to {args.save}")

    if args.apply:
        executed = executor.apply(recommendations)
        print(f"Applied {len(executed)} index(es) to {args.db}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
