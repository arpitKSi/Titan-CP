"""
Titan-CP — Curriculum Engine Tab
30-day topic plan with adaptive difficulty display.
"""

import customtkinter as ctk
import tkinter as tk


CURRICULUM = [
    (1,  2,  "Graph Theory",        ["graphs", "bfs", "dfs"]),
    (3,  3,  "Shortest Paths",      ["graphs", "shortest paths"]),
    (4,  5,  "Binary Search",       ["binary search"]),
    (6,  7,  "DSU / Union-Find",    ["dsu"]),
    (8,  9,  "Segment Tree",        ["data structures"]),
    (10, 10, "Sparse Table",        ["data structures"]),
    (11, 14, "Dynamic Programming", ["dp"]),
    (15, 16, "Bitmask DP",          ["bitmasks", "dp"]),
    (17, 18, "Trees & DFS",         ["trees", "dfs and similar"]),
    (19, 20, "String Algorithms",   ["strings"]),
    (21, 22, "Math & NT",           ["math", "number theory"]),
    (23, 24, "Greedy",              ["greedy"]),
    (25, 25, "Two Pointers",        ["two pointers"]),
    (26, 26, "Divide & Conquer",    ["divide and conquer"]),
    (27, 30, "Mixed Review",        []),
]


class CurriculumTab(ctk.CTkFrame):
    def __init__(self, parent, db, recommender, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self.recommender = recommender
        self._build()
        self.refresh()

    def _build(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=16)
        hdr.pack(fill="x", padx=20, pady=(20, 10))
        ctk.CTkLabel(hdr, text="🧩 Curriculum Engine",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color="#e94560").pack(side="left", padx=20, pady=14)

        # Day advance button
        ctk.CTkButton(hdr, text="▶ Advance Day", command=self._advance,
                      fg_color="#2b6cb0", hover_color="#1a4a8a", width=140).pack(
            side="right", padx=16, pady=14)

        # Adaptive info
        self.lbl_status = ctk.CTkLabel(hdr, text="",
                                        font=ctk.CTkFont(size=13), text_color="#a0aec0")
        self.lbl_status.pack(side="right", padx=8)

        # Body
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)

        # Left: topic list
        left = ctk.CTkScrollableFrame(body, fg_color="#1a1a2e", corner_radius=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(left, text="📅 30-Day Topic Plan",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color="#e2e8f0").pack(anchor="w", padx=16, pady=(12, 6))

        self.topic_rows = []
        current_day = int(self.db.get_setting("current_day", "1"))
        for start, end, topic, tags in CURRICULUM:
            row = ctk.CTkFrame(left, fg_color="#0f0f23", corner_radius=10)
            row.pack(fill="x", padx=10, pady=3)
            is_current = start <= current_day <= end
            is_done = end < current_day
            color = "#e94560" if is_current else "#48bb78" if is_done else "#4a5568"
            ctk.CTkLabel(row, text=f"Day {start}{'–'+str(end) if end!=start else ''}",
                         font=ctk.CTkFont(size=11), text_color="#718096",
                         width=70).pack(side="left", padx=(12, 4), pady=8)
            ctk.CTkLabel(row, text=topic,
                         font=ctk.CTkFont(size=13, weight="bold" if is_current else "normal"),
                         text_color=color).pack(side="left", padx=4)
            if is_current:
                ctk.CTkLabel(row, text="◀ TODAY",
                             font=ctk.CTkFont(size=10), text_color="#e94560").pack(side="right", padx=12)
            elif is_done:
                ctk.CTkLabel(row, text="✅",
                             font=ctk.CTkFont(size=12)).pack(side="right", padx=12)
            self.topic_rows.append(row)

        # Right: stats + difficulty gauge
        right = ctk.CTkFrame(body, fg_color="#1a1a2e", corner_radius=14)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(right, text="📊 Adaptive Status",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color="#e2e8f0").pack(anchor="w", padx=16, pady=(12, 4))

        self.lbl_day = ctk.CTkLabel(right, text="",
                                     font=ctk.CTkFont(size=32, weight="bold"),
                                     text_color="#e94560")
        self.lbl_day.pack(pady=(8, 0))
        self.lbl_topic_name = ctk.CTkLabel(right, text="",
                                            font=ctk.CTkFont(size=16),
                                            text_color="#e2e8f0")
        self.lbl_topic_name.pack()

        ctk.CTkLabel(right, text="Success Rate",
                     font=ctk.CTkFont(size=12), text_color="#718096").pack(pady=(20, 2))
        self.progress_rate = ctk.CTkProgressBar(right, width=200, height=14,
                                                 progress_color="#48bb78",
                                                 fg_color="#2d2d4e")
        self.progress_rate.pack(pady=(0, 4))
        self.lbl_rate_val = ctk.CTkLabel(right, text="",
                                          font=ctk.CTkFont(size=13), text_color="#a0aec0")
        self.lbl_rate_val.pack()

        ctk.CTkLabel(right, text="Rating Range",
                     font=ctk.CTkFont(size=12), text_color="#718096").pack(pady=(14, 2))
        self.lbl_rating = ctk.CTkLabel(right, text="",
                                        font=ctk.CTkFont(size=20, weight="bold"),
                                        text_color="#ffd700")
        self.lbl_rating.pack()

        self.lbl_suggestion = ctk.CTkLabel(right, text="",
                                            font=ctk.CTkFont(size=12),
                                            text_color="#a0aec0", wraplength=200)
        self.lbl_suggestion.pack(pady=(16, 0), padx=12)

    def refresh(self):
        plan = self.recommender.get_daily_plan()
        min_r, max_r = plan["rating_range"]
        rate = plan["success_rate"]
        day = plan["day"]

        self.lbl_day.configure(text=f"Day {day}")
        self.lbl_topic_name.configure(text=plan["topic"])
        self.progress_rate.set(rate)
        self.lbl_rate_val.configure(
            text=f"{rate*100:.0f}%  {'⬆️ Increase diff' if rate > 0.7 else '⬇️ Ease up' if rate < 0.4 else '✅ On track'}"
        )
        self.lbl_rating.configure(text=f"{min_r} – {max_r}")
        self.lbl_suggestion.configure(text=plan["suggestion"])
        self.lbl_status.configure(
            text=f"  Day {day}/30  •  {rate*100:.0f}% success rate  •  {min_r}–{max_r} rating range  ")

    def _advance(self):
        self.recommender.advance_day()
        self.refresh()
        # Rebuild topic list
        for w in self.topic_rows:
            w.destroy()
