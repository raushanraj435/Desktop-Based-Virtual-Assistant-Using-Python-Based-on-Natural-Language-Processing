import sqlite3
from pathlib import Path

class MemoryStore:
    def __init__(self, db_path):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self._initialize()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _initialize(self):
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def set(self, key, value):
        with self._connect() as conn:
            conn.execute("""
                INSERT INTO memories(key, value)
                VALUES(?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value
            """, (key.strip().lower(), value.strip()))

    def get(self, key):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM memories WHERE key = ?",
                (key.strip().lower(),)
            ).fetchone()
        return row[0] if row else None

    def all(self):
        with self._connect() as conn:
            return conn.execute(
                "SELECT key, value FROM memories ORDER BY id DESC"
            ).fetchall()
