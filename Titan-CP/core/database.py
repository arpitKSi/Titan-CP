"""
Titan-CP — Database Layer
SQLite ORM for all persistent data.
"""

import sqlite3
import os
import datetime
from pathlib import Path


DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "user_data.db")


def _connect():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


class Database:
    def __init__(self):
        self.conn = _connect()
        self._init_schema()
        self._seed_defaults()

    # ─────────────────────────────────────────────────────────────────
    #  Schema
    # ─────────────────────────────────────────────────────────────────

    def _init_schema(self):
        cur = self.conn.cursor()
        cur.executescript("""
        CREATE TABLE IF NOT EXISTS problems (
            id          TEXT PRIMARY KEY,
            rating      INTEGER DEFAULT 0,
            tags        TEXT DEFAULT '',
            status      TEXT DEFAULT 'unsolved',
            time_spent  INTEGER DEFAULT 0,
            mistake_type TEXT DEFAULT '',
            observations TEXT DEFAULT '',
            learnings   TEXT DEFAULT '',
            code        TEXT DEFAULT '',
            confidence  INTEGER DEFAULT 5,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
            url         TEXT DEFAULT '',
            platform    TEXT DEFAULT 'codeforces',
            test_cases  TEXT DEFAULT '[]'
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            start_time  TEXT,
            end_time    TEXT,
            problem_id  TEXT,
            result      TEXT DEFAULT 'ongoing'
        );

        CREATE TABLE IF NOT EXISTS mistakes (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            problem_id      TEXT,
            type            TEXT,
            description     TEXT DEFAULT '',
            fix_strategy    TEXT DEFAULT '',
            repeat_count    INTEGER DEFAULT 1,
            reattempt_date  TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS revisions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            problem_id  TEXT,
            due_date    TEXT,
            completed   INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS settings (
            key     TEXT PRIMARY KEY,
            value   TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS templates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT,
            tags        TEXT,
            code        TEXT,
            language    TEXT DEFAULT 'cpp'
        );
        """)
        self.conn.commit()

    def _seed_defaults(self):
        defaults = {
            "github_pat": "",
            "github_repo": "",
            "cf_handle": "",
            "workspace_path": os.path.join(os.path.dirname(os.path.dirname(__file__)), "workspace"),
            "daily_goal": "5",
            "min_rating": "1200",
            "max_rating": "2100",
            "daily_streak": "0",
            "last_active_date": "",
            "current_topic": "Graph Theory",
            "current_day": "1",
        }
        cur = self.conn.cursor()
        for k, v in defaults.items():
            cur.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, v))
        self.conn.commit()

    # ─────────────────────────────────────────────────────────────────
    #  Settings
    # ─────────────────────────────────────────────────────────────────

    def get_setting(self, key: str, default: str = "") -> str:
        cur = self.conn.cursor()
        row = cur.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        self.conn.execute(
            "INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, value)
        )
        self.conn.commit()

    def get_all_settings(self) -> dict:
        rows = self.conn.execute("SELECT key,value FROM settings").fetchall()
        return {r["key"]: r["value"] for r in rows}

    # ─────────────────────────────────────────────────────────────────
    #  Problems
    # ─────────────────────────────────────────────────────────────────

    def upsert_problem(self, pid: str, **kwargs):
        existing = self.get_problem(pid)
        if existing:
            sets = ", ".join(f"{k}=?" for k in kwargs)
            vals = list(kwargs.values()) + [pid]
            self.conn.execute(f"UPDATE problems SET {sets} WHERE id=?", vals)
        else:
            kwargs["id"] = pid
            cols = ", ".join(kwargs.keys())
            placeholders = ", ".join("?" * len(kwargs))
            self.conn.execute(
                f"INSERT INTO problems({cols}) VALUES({placeholders})",
                list(kwargs.values()),
            )
        self.conn.commit()

    def get_problem(self, pid: str) -> dict | None:
        row = self.conn.execute("SELECT * FROM problems WHERE id=?", (pid,)).fetchone()
        return dict(row) if row else None

    def get_all_problems(self) -> list:
        rows = self.conn.execute(
            "SELECT * FROM problems ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def get_problems_by_status(self, status: str) -> list:
        rows = self.conn.execute(
            "SELECT * FROM problems WHERE status=? ORDER BY created_at DESC", (status,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_recent_problems(self, n: int = 10) -> list:
        rows = self.conn.execute(
            "SELECT * FROM problems ORDER BY created_at DESC LIMIT ?", (n,)
        ).fetchall()
        return [dict(r) for r in rows]

    # ─────────────────────────────────────────────────────────────────
    #  Sessions
    # ─────────────────────────────────────────────────────────────────

    def start_session(self, problem_id: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO sessions(start_time, problem_id, result) VALUES(?,?,'ongoing')",
            (datetime.datetime.now().isoformat(), problem_id),
        )
        self.conn.commit()
        return cur.lastrowid

    def end_session(self, session_id: int, result: str):
        self.conn.execute(
            "UPDATE sessions SET end_time=?, result=? WHERE id=?",
            (datetime.datetime.now().isoformat(), result, session_id),
        )
        self.conn.commit()

    def get_sessions_today(self) -> list:
        today = datetime.date.today().isoformat()
        rows = self.conn.execute(
            "SELECT * FROM sessions WHERE start_time LIKE ?", (f"{today}%",)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_all_sessions(self) -> list:
        rows = self.conn.execute(
            "SELECT * FROM sessions ORDER BY start_time DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    # ─────────────────────────────────────────────────────────────────
    #  Mistakes
    # ─────────────────────────────────────────────────────────────────

    def add_mistake(self, problem_id: str, mistake_type: str, description: str,
                    fix_strategy: str = "", reattempt_days: int = 3):
        due = (datetime.date.today() + datetime.timedelta(days=reattempt_days)).isoformat()
        # Check for repeat
        row = self.conn.execute(
            "SELECT id, repeat_count FROM mistakes WHERE problem_id=? AND type=?",
            (problem_id, mistake_type),
        ).fetchone()
        if row:
            self.conn.execute(
                "UPDATE mistakes SET repeat_count=repeat_count+1, reattempt_date=? WHERE id=?",
                (due, row["id"]),
            )
        else:
            self.conn.execute(
                "INSERT INTO mistakes(problem_id,type,description,fix_strategy,reattempt_date) VALUES(?,?,?,?,?)",
                (problem_id, mistake_type, description, fix_strategy, due),
            )
        self.conn.commit()

    def get_all_mistakes(self) -> list:
        rows = self.conn.execute(
            "SELECT * FROM mistakes ORDER BY repeat_count DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def get_repeat_mistakes(self, threshold: int = 2) -> list:
        rows = self.conn.execute(
            "SELECT * FROM mistakes WHERE repeat_count >= ? ORDER BY repeat_count DESC",
            (threshold,),
        ).fetchall()
        return [dict(r) for r in rows]

    # ─────────────────────────────────────────────────────────────────
    #  Revisions
    # ─────────────────────────────────────────────────────────────────

    def schedule_revision(self, problem_id: str, days: int):
        due = (datetime.date.today() + datetime.timedelta(days=days)).isoformat()
        self.conn.execute(
            "INSERT INTO revisions(problem_id,due_date) VALUES(?,?)", (problem_id, due)
        )
        self.conn.commit()

    def get_due_revisions(self) -> list:
        today = datetime.date.today().isoformat()
        rows = self.conn.execute(
            "SELECT * FROM revisions WHERE due_date<=? AND completed=0", (today,)
        ).fetchall()
        return [dict(r) for r in rows]

    def complete_revision(self, rev_id: int):
        self.conn.execute("UPDATE revisions SET completed=1 WHERE id=?", (rev_id,))
        self.conn.commit()

    # ─────────────────────────────────────────────────────────────────
    #  Templates
    # ─────────────────────────────────────────────────────────────────

    def get_templates(self, search: str = "", tag: str = "") -> list:
        if search:
            rows = self.conn.execute(
                "SELECT * FROM templates WHERE name LIKE ? OR tags LIKE ?",
                (f"%{search}%", f"%{search}%"),
            ).fetchall()
        elif tag:
            rows = self.conn.execute(
                "SELECT * FROM templates WHERE tags LIKE ?", (f"%{tag}%",)
            ).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM templates").fetchall()
        return [dict(r) for r in rows]

    def add_template(self, name: str, tags: str, code: str, language: str = "cpp"):
        self.conn.execute(
            "INSERT INTO templates(name,tags,code,language) VALUES(?,?,?,?)",
            (name, tags, code, language),
        )
        self.conn.commit()

    def upsert_template(self, name: str, tags: str, code: str, language: str = "cpp"):
        self.conn.execute(
            "INSERT OR REPLACE INTO templates(name,tags,code,language) VALUES(?,?,?,?)",
            (name, tags, code, language),
        )
        self.conn.commit()

    # ─────────────────────────────────────────────────────────────────
    #  Analytics helpers
    # ─────────────────────────────────────────────────────────────────

    def get_success_rate_by_rating(self) -> dict:
        rows = self.conn.execute(
            "SELECT rating, status FROM problems WHERE rating > 0"
        ).fetchall()
        buckets: dict = {}
        for r in rows:
            b = (r["rating"] // 200) * 200
            if b not in buckets:
                buckets[b] = {"total": 0, "solved": 0}
            buckets[b]["total"] += 1
            if r["status"] == "solved":
                buckets[b]["solved"] += 1
        return buckets

    def get_tag_stats(self) -> dict:
        rows = self.conn.execute("SELECT tags, status FROM problems").fetchall()
        stats: dict = {}
        for r in rows:
            for tag in (r["tags"] or "").split(","):
                tag = tag.strip()
                if not tag:
                    continue
                if tag not in stats:
                    stats[tag] = {"total": 0, "solved": 0}
                stats[tag]["total"] += 1
                if r["status"] == "solved":
                    stats[tag]["solved"] += 1
        return stats

    def get_daily_solve_counts(self, days: int = 7) -> dict:
        result = {}
        today = datetime.date.today()
        for i in range(days - 1, -1, -1):
            d = (today - datetime.timedelta(days=i)).isoformat()
            count = self.conn.execute(
                "SELECT COUNT(*) as c FROM sessions WHERE start_time LIKE ? AND result='solved'",
                (f"{d}%",),
            ).fetchone()["c"]
            result[d] = count
        return result

    def update_streak(self):
        today = datetime.date.today().isoformat()
        last = self.get_setting("last_active_date")
        streak = int(self.get_setting("daily_streak", "0"))
        if last == today:
            return streak
        yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        if last == yesterday:
            streak += 1
        else:
            streak = 1
        self.set_setting("daily_streak", str(streak))
        self.set_setting("last_active_date", today)
        return streak

    def get_weakest_topic(self) -> str:
        stats = self.get_tag_stats()
        if not stats:
            return "N/A"
        worst = min(
            stats.items(),
            key=lambda x: (x[1]["solved"] / x[1]["total"]) if x[1]["total"] > 0 else 0,
        )
        return worst[0]
