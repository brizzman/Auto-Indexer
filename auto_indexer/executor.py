"""DDL executor for SQLite databases.

The executor applies recommended indexes to a SQLite database and provides
introspection helpers used by the GUI and CLI.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, List

from .analyzer import IndexRecommendation


class ExecutorError(RuntimeError):
    """Raised when a DDL operation fails."""


class SQLiteExecutor:
    """Apply index recommendations to a SQLite database."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)

    @contextmanager
    def connection(self):
        """Yield a sqlite3 connection with autocommit disabled."""
        conn = sqlite3.connect(str(self.db_path))
        try:
            yield conn
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise ExecutorError(str(exc)) from exc
        finally:
            conn.close()

    def apply(self, recommendations: Iterable[IndexRecommendation]) -> List[str]:
        """Apply a sequence of recommendations and return executed DDL statements."""
        executed: List[str] = []
        with self.connection() as conn:
            cursor = conn.cursor()
            for recommendation in recommendations:
                try:
                    cursor.execute(recommendation.ddl)
                    executed.append(recommendation.ddl)
                except sqlite3.Error as exc:
                    raise ExecutorError(
                        f"Failed to create index {recommendation.name}: {exc}"
                    ) from exc
        return executed

    def existing_indexes(self) -> List[dict]:
        """Return metadata about indexes currently defined in the database."""
        with self.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name, tbl_name, sql FROM sqlite_master "
                "WHERE type = 'index' AND sql IS NOT NULL"
            )
            return [
                {"name": row[0], "table": row[1], "sql": row[2]}
                for row in cursor.fetchall()
            ]

    def tables(self) -> List[str]:
        """Return the list of user tables in the database."""
        with self.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
            )
            return [row[0] for row in cursor.fetchall()]

    def table_columns(self, table: str) -> List[str]:
        """Return column names for the given table."""
        with self.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"PRAGMA table_info({table})")
            return [row[1] for row in cursor.fetchall()]

    def initialize_sample(self) -> None:
        """Create a small sample schema for demonstration purposes."""
        ddl = [
            """CREATE TABLE IF NOT EXISTS users (
                   id INTEGER PRIMARY KEY,
                   email TEXT,
                   country TEXT,
                   created_at TEXT
               )""",
            """CREATE TABLE IF NOT EXISTS orders (
                   id INTEGER PRIMARY KEY,
                   user_id INTEGER,
                   status TEXT,
                   total REAL,
                   created_at TEXT
               )""",
            """CREATE TABLE IF NOT EXISTS products (
                   id INTEGER PRIMARY KEY,
                   sku TEXT,
                   category TEXT,
                   price REAL
               )""",
        ]
        with self.connection() as conn:
            cursor = conn.cursor()
            for statement in ddl:
                cursor.execute(statement)
