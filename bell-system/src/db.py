import sqlite3
from pathlib import Path
from typing import Any


class ScheduleDatabase:
    """SQLite wrapper for bell schedules and app settings."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schedules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    time TEXT NOT NULL,
                    sound_path TEXT NOT NULL,
                    volume INTEGER NOT NULL,
                    fade_enabled INTEGER NOT NULL DEFAULT 0,
                    fade_ms INTEGER NOT NULL DEFAULT 500,
                    days TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_time
                ON schedules(time)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS quick_bells (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    sound_path TEXT NOT NULL,
                    volume INTEGER NOT NULL,
                    fade_enabled INTEGER NOT NULL DEFAULT 0,
                    fade_ms INTEGER NOT NULL DEFAULT 500
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def fetch_schedules(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, time, sound_path, volume, fade_enabled, fade_ms, days FROM schedules ORDER BY time"
            ).fetchall()
        return [dict(row) for row in rows]

    def upsert_schedule(
        self,
        schedule_id: int | None,
        time_value: str,
        sound_path: str,
        volume: int,
        fade_enabled: bool,
        fade_ms: int,
        days: list[str],
    ) -> None:
        day_blob = ",".join(sorted(days))
        with self._connect() as conn:
            if schedule_id is None:
                conn.execute(
                    """
                    INSERT INTO schedules(time, sound_path, volume, fade_enabled, fade_ms, days)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (time_value, sound_path, volume, int(fade_enabled), fade_ms, day_blob),
                )
            else:
                conn.execute(
                    """
                    UPDATE schedules
                    SET time = ?, sound_path = ?, volume = ?, fade_enabled = ?, fade_ms = ?, days = ?
                    WHERE id = ?
                    """,
                    (time_value, sound_path, volume, int(fade_enabled), fade_ms, day_blob, schedule_id),
                )
            conn.commit()

    def delete_schedule(self, schedule_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM schedules WHERE id = ?", (schedule_id,))
            conn.commit()

    def fetch_quick_bells(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, name, sound_path, volume, fade_enabled, fade_ms FROM quick_bells ORDER BY name"
            ).fetchall()
        return [dict(row) for row in rows]

    def create_quick_bell(
        self, name: str, sound_path: str, volume: int, fade_enabled: bool, fade_ms: int
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO quick_bells(name, sound_path, volume, fade_enabled, fade_ms)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, sound_path, volume, int(fade_enabled), fade_ms),
            )
            conn.commit()

    def delete_quick_bell(self, quick_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM quick_bells WHERE id = ?", (quick_id,))
            conn.commit()

    def get_setting(self, key: str, default: str) -> str:
        with self._connect() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            if row is None:
                return default
            return str(row["value"])

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO settings(key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )
            conn.commit()
