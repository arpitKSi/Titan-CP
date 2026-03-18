"""
Titan-CP — Problem Recommender
Generates daily problem recommendations with adaptive difficulty.
"""

import random
from core.database import Database
from core.cf_manager import CFManager


# 30-day curriculum map
CURRICULUM = [
    ("Graph Theory", ["graphs", "bfs", "dfs"]),          # Day 1-2
    ("Graph Theory", ["graphs", "shortest paths"]),       # Day 3
    ("Binary Search", ["binary search"]),                 # Day 4-5
    ("DSU", ["dsu"]),                                     # Day 6-7
    ("Segment Tree", ["data structures"]),                # Day 8-9
    ("Sparse Table", ["data structures"]),                # Day 10
    ("Dynamic Programming", ["dp"]),                      # Day 11-14
    ("Bitmask DP", ["bitmasks", "dp"]),                   # Day 15-16
    ("Trees", ["trees", "dfs and similar"]),              # Day 17-18
    ("String Algorithms", ["strings"]),                   # Day 19-20
    ("Math & Number Theory", ["math", "number theory"]),  # Day 21-22
    ("Greedy", ["greedy"]),                               # Day 23-24
    ("Two Pointers", ["two pointers"]),                   # Day 25
    ("Divide & Conquer", ["divide and conquer"]),         # Day 26
    ("Mixed Review", []),                                 # Day 27-30
]

STUCK_PROMPTS = [
    "Can you binary search the answer?",
    "Is this a functional graph?",
    "Can sorting simplify it?",
    "Is this prefix/suffix computable?",
    "Can you reduce this to a known problem?",
    "Is there a greedy observation?",
    "What happens if you process elements in reverse?",
    "Can you model this as a graph problem?",
    "Is there a pattern in small cases?",
    "Can DP states be reduced?",
    "Is this a range-query problem?",
    "Think about the complement — what's easier to count?",
]


class Recommender:
    def __init__(self, db: Database, cf: CFManager):
        self.db = db
        self.cf = cf

    # ─────────────────────────────────────────────────────────────────
    #  Adaptive difficulty
    # ─────────────────────────────────────────────────────────────────

    def _get_success_rate(self) -> float:
        sessions = self.db.get_all_sessions()
        if not sessions:
            return 0.5
        solved = sum(1 for s in sessions if s["result"] == "solved")
        return solved / len(sessions)

    def get_adaptive_rating_range(self) -> tuple[int, int]:
        min_r = int(self.db.get_setting("min_rating", "1200"))
        max_r = int(self.db.get_setting("max_rating", "2100"))
        rate = self._get_success_rate()
        if rate > 0.70:
            min_r = min(min_r + 100, 2000)
            max_r = min(max_r + 100, 2400)
        elif rate < 0.40:
            min_r = max(min_r - 100, 800)
            max_r = max(max_r - 100, 1400)
        return min_r, max_r

    # ─────────────────────────────────────────────────────────────────
    #  Current curriculum topic
    # ─────────────────────────────────────────────────────────────────

    def get_current_topic(self) -> dict:
        day = int(self.db.get_setting("current_day", "1"))
        idx = min(day - 1, len(CURRICULUM) - 1)
        topic, tags = CURRICULUM[idx]
        return {"day": day, "topic": topic, "tags": tags}

    def advance_day(self):
        day = int(self.db.get_setting("current_day", "1"))
        self.db.set_setting("current_day", str(day + 1))
        topic_info = self.get_current_topic()
        self.db.set_setting("current_topic", topic_info["topic"])

    # ─────────────────────────────────────────────────────────────────
    #  Daily recommendations
    # ─────────────────────────────────────────────────────────────────

    def get_daily_plan(self) -> dict:
        topic_info = self.get_current_topic()
        min_r, max_r = self.get_adaptive_rating_range()

        rate = self._get_success_rate()
        due_revisions = self.db.get_due_revisions()

        return {
            "topic": topic_info["topic"],
            "tags": topic_info["tags"],
            "day": topic_info["day"],
            "success_rate": rate,
            "rating_range": (min_r, max_r),
            "revision_count": len(due_revisions),
            "suggestion": (
                "⬆️ Increase difficulty — great performance!"
                if rate > 0.70
                else "⬇️ Ease up — consolidate before pushing harder."
                if rate < 0.40
                else "✅ On track — maintain current pace."
            ),
        }

    # ─────────────────────────────────────────────────────────────────
    #  Stuck? prompts
    # ─────────────────────────────────────────────────────────────────

    def get_stuck_hints(self, tags: str = "") -> list:
        hints = list(STUCK_PROMPTS)
        random.shuffle(hints)
        # Tag-specific first hints
        tag_list = [t.strip().lower() for t in tags.split(",")]
        priority = []
        if "binary search" in tag_list:
            priority.insert(0, "Can you binary search the answer?")
        if "graphs" in tag_list or "bfs" in tag_list or "dfs" in tag_list:
            priority.insert(0, "Can you model this as a graph problem?")
        if "dp" in tag_list:
            priority.insert(0, "Can DP states be reduced?")
        # Deduplicate
        final = priority + [h for h in hints if h not in priority]
        return final[:3]

    # ─────────────────────────────────────────────────────────────────
    #  Burnout detection
    # ─────────────────────────────────────────────────────────────────

    def check_burnout(self) -> bool:
        sessions = self.db.get_all_sessions()
        if len(sessions) < 4:
            return False
        last_4 = sessions[:4]
        consecutive_fails = all(s["result"] in ("failed", "rage_quit") for s in last_4)
        return consecutive_fails

    # ─────────────────────────────────────────────────────────────────
    #  Virtual contest
    # ─────────────────────────────────────────────────────────────────

    def generate_virtual_contest(self) -> list:
        min_r, max_r = self.get_adaptive_rating_range()
        ratings = [
            min_r,
            min_r + 200,
            min_r + 400,
            min_r + 600,
        ]
        return [{"rating": r, "label": f"Problem {chr(65+i)}"} for i, r in enumerate(ratings)]
