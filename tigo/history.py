"""Historial de navegacion en SQLite (rapido y sin cargar todo en memoria)."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path


class History:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path))
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS visits (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   url TEXT NOT NULL,
                   title TEXT NOT NULL DEFAULT '',
                   ts REAL NOT NULL
               )"""
        )
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_visits_ts ON visits(ts DESC)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_visits_url ON visits(url)")
        self.conn.commit()
        self._last_url = ""
        self._last_ts = 0.0

    # ------------------------------------------------------------------ alta
    def add(self, url: str, title: str = "") -> None:
        if not url or url.startswith(("tigo://", "file://", "devtools://")):
            return
        now = time.time()
        if url == self._last_url and now - self._last_ts < 20:
            return
        self._last_url, self._last_ts = url, now
        self.conn.execute(
            "INSERT INTO visits (url, title, ts) VALUES (?, ?, ?)", (url, title or url, now)
        )
        self.conn.commit()

    # -------------------------------------------------------------- consulta
    def search(self, query: str = "", limit: int = 500, since: float | None = None):
        sql = "SELECT id, url, title, ts FROM visits WHERE 1=1"
        params: list = []
        if query:
            sql += " AND (url LIKE ? OR title LIKE ?)"
            like = f"%{query}%"
            params += [like, like]
        if since:
            sql += " AND ts >= ?"
            params.append(since)
        sql += " ORDER BY ts DESC LIMIT ?"
        params.append(limit)
        return self.conn.execute(sql, params).fetchall()

    def recent(self, limit: int = 8):
        """Ultimas paginas distintas."""
        return self.conn.execute(
            """SELECT url, title, MAX(ts) AS ts FROM visits
               WHERE url NOT LIKE 'tigo://%'
               GROUP BY url ORDER BY ts DESC LIMIT ?""",
            (limit,),
        ).fetchall()

    def most_visited(self, limit: int = 8):
        return self.conn.execute(
            """SELECT url, title, COUNT(*) AS hits FROM visits
               WHERE url NOT LIKE 'tigo://%'
               GROUP BY url ORDER BY hits DESC, MAX(ts) DESC LIMIT ?""",
            (limit,),
        ).fetchall()

    def suggestions(self, text: str, limit: int = 8) -> list[str]:
        if not text:
            return []
        like = f"%{text}%"
        rows = self.conn.execute(
            """SELECT url FROM visits
               WHERE url LIKE ? OR title LIKE ?
               GROUP BY url ORDER BY MAX(ts) DESC LIMIT ?""",
            (like, like, limit),
        ).fetchall()
        return [row[0] for row in rows]

    # -------------------------------------------------------------- borrado
    def delete(self, row_id: int) -> None:
        self.conn.execute("DELETE FROM visits WHERE id = ?", (row_id,))
        self.conn.commit()

    def delete_url(self, url: str) -> None:
        self.conn.execute("DELETE FROM visits WHERE url = ?", (url,))
        self.conn.commit()

    def clear(self, since: float | None = None) -> None:
        if since:
            self.conn.execute("DELETE FROM visits WHERE ts >= ?", (since,))
        else:
            self.conn.execute("DELETE FROM visits")
        self.conn.commit()

    def close(self) -> None:
        try:
            self.conn.close()
        except sqlite3.Error:
            pass
