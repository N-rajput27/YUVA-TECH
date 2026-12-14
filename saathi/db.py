import sqlite3
import threading
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS students(
  id INTEGER PRIMARY KEY,            -- Telegram user id
  name TEXT DEFAULT '', class_level TEXT DEFAULT '', language TEXT DEFAULT '',
  interests TEXT DEFAULT '', summary TEXT DEFAULT '',
  consent INTEGER DEFAULT 0, state TEXT DEFAULT 'language',
  created_at TEXT, last_active TEXT, msgs_since_summary INTEGER DEFAULT 0,
  last_followup_at TEXT
);
CREATE TABLE IF NOT EXISTS messages(
  id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, role TEXT, content TEXT, ts TEXT
);
CREATE TABLE IF NOT EXISTS goals(
  id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, text TEXT,
  status TEXT DEFAULT 'active', created_at TEXT
);
CREATE TABLE IF NOT EXISTS tasks(
  id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, goal_id INTEGER, text TEXT,
  source TEXT DEFAULT 'ai', status TEXT DEFAULT 'open', note TEXT DEFAULT '',
  created_at TEXT, done_at TEXT
);
CREATE TABLE IF NOT EXISTS checkins(
  id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, score INTEGER, ts TEXT
);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, kind TEXT, meta TEXT DEFAULT '', ts TEXT
);
"""


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def parse(ts):
    return datetime.fromisoformat(ts) if ts else None


class Database:
    def __init__(self, path: str = "saathi.db"):
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    def execute(self, sql, params=()):
        with self._lock:
            cur = self._conn.execute(sql, params)
            self._conn.commit()
            return cur.lastrowid

    def one(self, sql, params=()):
        with self._lock:
            return self._conn.execute(sql, params).fetchone()

    def all(self, sql, params=()):
        with self._lock:
            return self._conn.execute(sql, params).fetchall()
