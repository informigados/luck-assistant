"""Local reminders. Each change is an explicit action in the panel."""
from __future__ import annotations

from contextlib import closing, contextmanager
from datetime import datetime, UTC
import sqlite3
from uuid import uuid4

from .config import DATA_DIR


@contextmanager
def _database():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DATA_DIR / "reminders.sqlite3", timeout=5)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("""CREATE TABLE IF NOT EXISTS reminders (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, due_at TEXT NOT NULL, completed INTEGER NOT NULL DEFAULT 0
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS reminder_alerts (
            reminder_id TEXT PRIMARY KEY REFERENCES reminders(id) ON DELETE CASCADE
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS reminder_preferences (
            singleton INTEGER PRIMARY KEY CHECK (singleton=1), enabled INTEGER NOT NULL CHECK (enabled IN (0,1))
        )""")
        yield db


def list_reminders():
    with _database() as db:
        return [dict(row) for row in db.execute("SELECT * FROM reminders ORDER BY completed, due_at LIMIT 100")]


def _notifications_enabled(db):
    row = db.execute("SELECT enabled FROM reminder_preferences WHERE singleton=1").fetchone()
    return bool(row and row["enabled"])


def notification_preference():
    with _database() as db:
        return _notifications_enabled(db)


def set_notification_preference(enabled):
    if type(enabled) is not bool:
        raise ValueError("Select whether reminder notifications are enabled.")
    with _database() as db:
        db.execute("INSERT OR REPLACE INTO reminder_preferences VALUES (1, ?)", (enabled,))


def dispatch_due_notifications(show_notification, *, now=None):
    """Submit one aggregate alert and record it only after the native call succeeds."""
    scheduled = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
    with _database() as db:
        if not _notifications_enabled(db):
            return 0
        db.execute("BEGIN IMMEDIATE")
        if not _notifications_enabled(db):
            return 0
        ids = [row["id"] for row in db.execute("""
            SELECT id FROM reminders WHERE completed=0 AND due_at <= ?
            AND NOT EXISTS (SELECT 1 FROM reminder_alerts WHERE reminder_id=reminders.id)
        """, (scheduled,))]
        if ids:
            show_notification(len(ids))
            db.executemany("INSERT INTO reminder_alerts VALUES (?)", ((key,) for key in ids))
        return len(ids)


def update_reminders(payload):
    action = payload.get("action")
    with _database() as db:
        if action == "create":
            title = payload.get("title")
            due_at = payload.get("due_at")
            if not isinstance(title, str) or not 1 <= len(title.strip()) <= 120 or not isinstance(due_at, str):
                raise ValueError("Enter a reminder title and time.")
            due = datetime.fromisoformat(due_at)
            if due.tzinfo is None or due <= datetime.now(UTC):
                raise ValueError("Choose a future time with a timezone.")
            cursor = db.execute(
                """INSERT INTO reminders (id, title, due_at)
                   SELECT ?, ?, ? WHERE (SELECT count(*) FROM reminders) < 100""",
                (uuid4().hex, title.strip(), due.astimezone(UTC).isoformat()),
            )
            if not cursor.rowcount:
                raise ValueError("Remove an old reminder before creating another.")
        elif action in ("complete", "delete"):
            key = payload.get("id")
            if not isinstance(key, str) or len(key) != 32:
                raise ValueError("Invalid reminder.")
            if action == "complete":
                db.execute("UPDATE reminders SET completed=1 WHERE id=?", (key,))
            else:
                db.execute("DELETE FROM reminders WHERE id=?", (key,))
        else:
            raise ValueError("Invalid reminder action.")
    return list_reminders()
