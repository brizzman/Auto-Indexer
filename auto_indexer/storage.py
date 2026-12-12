"""Persistence layer for index recommendations.

Recommendations are stored as JSON, so they can be inspected, exported or
loaded back into the analyzer for incremental refinement.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import List

from .analyzer import IndexRecommendation


class RecommendationStore:
    """Simple JSON-backed store for recommendations."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def save(self, recommendations: List[IndexRecommendation]) -> None:
        """Persist recommendations to disk."""
        payload = [asdict(rec) for rec in recommendations]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self) -> List[IndexRecommendation]:
        """Load recommendations previously saved with :meth:`save`."""
        if not self.path.exists():
            return []
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return [
            IndexRecommendation(
                table=item["table"],
                columns=tuple(item["columns"]),
                score=item["score"],
                reasons=item.get("reasons", []),
            )
            for item in data
        ]
