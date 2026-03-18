"""
Titan-CP — Codeforces API Manager
Fetches problem metadata and user submissions.
"""

import requests
import json
from typing import Optional


CF_BASE = "https://codeforces.com/api"


class CFManager:
    def __init__(self, handle: str = ""):
        self.handle = handle

    # ─────────────────────────────────────────────────────────────────
    #  Problem metadata
    # ─────────────────────────────────────────────────────────────────

    def fetch_problem(self, contest_id: str, index: str) -> Optional[dict]:
        """Returns {rating, tags, name} or None on failure."""
        try:
            url = f"{CF_BASE}/problemset.problems"
            resp = requests.get(url, timeout=10)
            data = resp.json()
            if data.get("status") != "OK":
                return None
            problems = data["result"]["problems"]
            for p in problems:
                if str(p.get("contestId")) == str(contest_id) and p.get("index") == index.upper():
                    return {
                        "rating": p.get("rating", 0),
                        "tags": ", ".join(p.get("tags", [])),
                        "name": p.get("name", ""),
                    }
        except Exception:
            pass
        return None

    def fetch_problem_from_url(self, url: str) -> Optional[dict]:
        """
        Parse Codeforces URL and return metadata.
        Handles:
          https://codeforces.com/problemset/problem/1900/D
          https://codeforces.com/contest/1900/problem/D
        """
        try:
            parts = url.rstrip("/").split("/")
            if "problem" in parts:
                idx = parts.index("problem")
                contest_id = parts[idx - 1]
                index = parts[idx + 1]
            else:
                return None
            return self.fetch_problem(contest_id, index)
        except Exception:
            return None

    def parse_problem_id_from_url(self, url: str) -> str:
        """Returns e.g. '1900D' from the URL."""
        try:
            parts = url.rstrip("/").split("/")
            if "problem" in parts:
                idx = parts.index("problem")
                contest_id = parts[idx - 1]
                index = parts[idx + 1]
                return f"{contest_id}{index.upper()}"
        except Exception:
            pass
        return ""

    # ─────────────────────────────────────────────────────────────────
    #  User submissions
    # ─────────────────────────────────────────────────────────────────

    def fetch_user_submissions(self, handle: str = "", count: int = 100) -> list:
        """Returns list of submission dicts."""
        handle = handle or self.handle
        if not handle:
            return []
        try:
            url = f"{CF_BASE}/user.status?handle={handle}&count={count}"
            resp = requests.get(url, timeout=10)
            data = resp.json()
            if data.get("status") != "OK":
                return []
            return data["result"]
        except Exception:
            return []

    def get_solved_problems(self, handle: str = "") -> set:
        """Returns set of solved problem IDs like '1900D'."""
        subs = self.fetch_user_submissions(handle)
        solved = set()
        for s in subs:
            if s.get("verdict") == "OK":
                p = s.get("problem", {})
                cid = p.get("contestId", "")
                idx = p.get("index", "")
                if cid and idx:
                    solved.add(f"{cid}{idx}")
        return solved

    def get_user_rating(self, handle: str = "") -> int:
        """Returns current Codeforces rating."""
        handle = handle or self.handle
        if not handle:
            return 0
        try:
            url = f"{CF_BASE}/user.info?handles={handle}"
            resp = requests.get(url, timeout=10)
            data = resp.json()
            if data.get("status") == "OK":
                return data["result"][0].get("rating", 0)
        except Exception:
            pass
        return 0

    def fetch_problems_by_rating(self, min_rating: int, max_rating: int, tags: list = None) -> list:
        """Returns list of problems filtered by rating range and optional tags."""
        try:
            url = f"{CF_BASE}/problemset.problems"
            if tags:
                tag_str = ";".join(tags)
                url += f"?tags={tag_str}"
            resp = requests.get(url, timeout=10)
            data = resp.json()
            if data.get("status") != "OK":
                return []
            problems = data["result"]["problems"]
            filtered = [
                p for p in problems
                if min_rating <= p.get("rating", 0) <= max_rating
            ]
            return filtered
        except Exception:
            return []
