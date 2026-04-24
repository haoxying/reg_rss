"""SQLite-backed state for deduplication.

We only need to answer one question per entry: have we seen this GUID before?
A single-table SQLite file is overkill in one direction (schema-wise) and just
right in another (durable, zero-install, trivially inspectable).
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional


SCHEMA = """
CREATE TABLE IF NOT EXISTS seen_items (
    guid        TEXT PRIMARY KEY,
    source      TEXT NOT NULL,
    title       TEXT NOT NULL,
    link        TEXT,
    published   TEXT,
    first_seen  TEXT NOT NULL,
    score       INTEGER
);
CREATE INDEX IF NOT EXISTS idx_seen_first_seen ON seen_items(first_seen);
CREATE INDEX IF NOT EXISTS idx_seen_source     ON seen_items(source);
"""


class State:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as cx:
            cx.executescript(SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        cx = sqlite3.connect(self.db_path)
        try:
            yield cx
            cx.commit()
        finally:
            cx.close()

    def is_seen(self, guid: str) -> bool:
        with self._conn() as cx:
            row = cx.execute(
                "SELECT 1 FROM seen_items WHERE guid = ?", (guid,)
            ).fetchone()
        return row is not None

    def mark_seen(
        self,
        guid: str,
        source: str,
        title: str,
        link: Optional[str],
        published: Optional[str],
        score: int,
    ) -> None:
        with self._conn() as cx:
            cx.execute(
                """
                INSERT OR IGNORE INTO seen_items
                (guid, source, title, link, published, first_seen, score)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    guid,
                    source,
                    title,
                    link,
                    published,
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    score,
                ),
            )
