"""
Titan-CP — Spaced Repetition Scheduler
Assigns next review dates based on mistake type.
"""

import datetime
from core.database import Database


# Days until next review per mistake type
REVIEW_INTERVALS = {
    "Logic": [4, 10, 21],
    "Implementation": [2, 5, 14],
    "Concept Gap": [3, 7, 14],
    "Panic": [2, 4, 10],
}

DEFAULT_INTERVAL = [3, 7, 14]


class Scheduler:
    def __init__(self, db: Database):
        self.db = db

    def schedule(self, problem_id: str, mistake_type: str, pass_count: int = 0):
        """Schedule a revision based on mistake type and how many times reviewed."""
        intervals = REVIEW_INTERVALS.get(mistake_type, DEFAULT_INTERVAL)
        idx = min(pass_count, len(intervals) - 1)
        days = intervals[idx]
        self.db.schedule_revision(problem_id, days)
        return days

    def get_today_revisions(self) -> list:
        return self.db.get_due_revisions()

    def complete(self, rev_id: int):
        self.db.complete_revision(rev_id)

    def get_upcoming_revisions(self, days_ahead: int = 7) -> list:
        cutoff = (datetime.date.today() + datetime.timedelta(days=days_ahead)).isoformat()
        rows = self.db.conn.execute(
            "SELECT * FROM revisions WHERE due_date<=? AND completed=0 ORDER BY due_date",
            (cutoff,),
        ).fetchall()
        return [dict(r) for r in rows]
