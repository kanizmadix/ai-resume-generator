"""
SQLite-backed storage layer using stdlib sqlite3 (no ORM).

Tables:
  - resumes
  - cover_letters
  - skill_matches
  - interview_preps
  - job_analyses
"""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, Iterator, List, Optional

from config import settings
from logger import get_logger

logger = get_logger(__name__)

_lock = threading.Lock()
_initialized_paths: set = set()


def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    path = db_path or settings.sqlite_path
    conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def get_conn(db_path: Optional[str] = None) -> Iterator[sqlite3.Connection]:
    """Yield a connection, ensuring schema is initialized."""
    init_db(db_path)
    conn = _connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: Optional[str] = None) -> None:
    """Create all tables idempotently."""
    path = db_path or settings.sqlite_path
    with _lock:
        if path in _initialized_paths:
            return
        conn = _connect(path)
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS resumes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    job_title TEXT NOT NULL,
                    template TEXT,
                    content TEXT NOT NULL,
                    input_tokens INTEGER DEFAULT 0,
                    output_tokens INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS cover_letters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    job_title TEXT NOT NULL,
                    variant TEXT,
                    content TEXT NOT NULL,
                    input_tokens INTEGER DEFAULT 0,
                    output_tokens INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS skill_matches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    candidate_skills TEXT NOT NULL,
                    job_description TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS interview_preps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_title TEXT,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS job_analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_description TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE INDEX IF NOT EXISTS idx_resumes_created ON resumes(created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_cover_letters_created ON cover_letters(created_at DESC);
                """
            )
            _initialized_paths.add(path)
        finally:
            conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# Save helpers
# ─────────────────────────────────────────────────────────────────────────────
def save_resume(
    name: str,
    job_title: str,
    content: str,
    template: Optional[str] = None,
    input_tokens: int = 0,
    output_tokens: int = 0,
    db_path: Optional[str] = None,
) -> int:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO resumes (name, job_title, template, content, input_tokens, output_tokens)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, job_title, template, content, input_tokens, output_tokens),
        )
        return int(cur.lastrowid)


def save_cover_letter(
    name: str,
    job_title: str,
    content: str,
    variant: Optional[str] = None,
    input_tokens: int = 0,
    output_tokens: int = 0,
    db_path: Optional[str] = None,
) -> int:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO cover_letters (name, job_title, variant, content, input_tokens, output_tokens)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, job_title, variant, content, input_tokens, output_tokens),
        )
        return int(cur.lastrowid)


def save_skill_match(
    candidate_skills: str,
    job_description: str,
    result: Dict[str, Any],
    db_path: Optional[str] = None,
) -> int:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO skill_matches (candidate_skills, job_description, result_json)
               VALUES (?, ?, ?)""",
            (candidate_skills, job_description, json.dumps(result)),
        )
        return int(cur.lastrowid)


def save_interview_prep(
    job_title: Optional[str],
    result: Dict[str, Any],
    db_path: Optional[str] = None,
) -> int:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO interview_preps (job_title, result_json)
               VALUES (?, ?)""",
            (job_title, json.dumps(result)),
        )
        return int(cur.lastrowid)


def save_job_analysis(
    job_description: str,
    result: Dict[str, Any],
    db_path: Optional[str] = None,
) -> int:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO job_analyses (job_description, result_json)
               VALUES (?, ?)""",
            (job_description, json.dumps(result)),
        )
        return int(cur.lastrowid)


# ─────────────────────────────────────────────────────────────────────────────
# Read helpers
# ─────────────────────────────────────────────────────────────────────────────
TYPE_TABLE_MAP = {
    "resume": "resumes",
    "cover_letter": "cover_letters",
    "skill_match": "skill_matches",
    "interview_prep": "interview_preps",
    "job_analysis": "job_analyses",
}


def _row_to_history(rtype: str, row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    name = d.get("name")
    job_title = d.get("job_title")
    snippet_source = d.get("content") or d.get("result_json") or ""
    snippet = (snippet_source or "")[:240]
    return {
        "id": d["id"],
        "type": rtype,
        "name": name,
        "job_title": job_title,
        "snippet": snippet,
        "created_at": d["created_at"],
    }


def list_history(
    limit: int = 50,
    offset: int = 0,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List recent records across all tables, newest first."""
    items: List[Dict[str, Any]] = []
    with get_conn(db_path) as conn:
        for rtype, table in TYPE_TABLE_MAP.items():
            cols = "id, created_at"
            if table in ("resumes", "cover_letters"):
                cols = "id, name, job_title, content, created_at"
            rows = conn.execute(
                f"SELECT {cols} FROM {table} ORDER BY datetime(created_at) DESC LIMIT ?",
                (limit + offset,),
            ).fetchall()
            for row in rows:
                items.append(_row_to_history(rtype, row))
    items.sort(key=lambda x: x["created_at"], reverse=True)
    return items[offset : offset + limit]


def get_record(
    record_type: str,
    record_id: int,
    db_path: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    table = TYPE_TABLE_MAP.get(record_type)
    if not table:
        return None
    with get_conn(db_path) as conn:
        row = conn.execute(
            f"SELECT * FROM {table} WHERE id = ?", (record_id,)
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        if "result_json" in d and d["result_json"]:
            try:
                d["result"] = json.loads(d["result_json"])
            except json.JSONDecodeError:
                d["result"] = None
        return d


def delete_record(
    record_type: str,
    record_id: int,
    db_path: Optional[str] = None,
) -> bool:
    table = TYPE_TABLE_MAP.get(record_type)
    if not table:
        return False
    with get_conn(db_path) as conn:
        cur = conn.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))
        return cur.rowcount > 0


def search_by_keyword(
    keyword: str,
    limit: int = 50,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Naive LIKE search across resumes + cover_letters content."""
    pat = f"%{keyword}%"
    items: List[Dict[str, Any]] = []
    with get_conn(db_path) as conn:
        for rtype, table in (("resume", "resumes"), ("cover_letter", "cover_letters")):
            rows = conn.execute(
                f"""SELECT id, name, job_title, content, created_at FROM {table}
                    WHERE content LIKE ? OR name LIKE ? OR job_title LIKE ?
                    ORDER BY datetime(created_at) DESC LIMIT ?""",
                (pat, pat, pat, limit),
            ).fetchall()
            for row in rows:
                items.append(_row_to_history(rtype, row))
    items.sort(key=lambda x: x["created_at"], reverse=True)
    return items[:limit]


def db_health(db_path: Optional[str] = None) -> bool:
    """Return True if the DB is reachable and tables exist."""
    try:
        with get_conn(db_path) as conn:
            conn.execute("SELECT 1 FROM resumes LIMIT 1").fetchone()
        return True
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("db health check failed", extra={"error": str(exc)})
        return False
