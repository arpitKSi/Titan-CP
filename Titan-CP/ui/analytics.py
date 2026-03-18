"""
Titan-CP — Performance Analytics Tab
Charts: accuracy vs difficulty, time vs success, topic heatmap, choke problems.
"""

import customtkinter as ctk
import tkinter as tk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import numpy as np


_BG = "#0f0f23"
_ACCENT = "#e94560"
_GREEN = "#48bb78"
_TEXT = "#a0aec0"


def _style_ax(ax):
    ax.set_facecolor(_BG)
    ax.tick_params(colors=_TEXT, labelsize=9)
    for spine in ax.spines.values():
        spine.set_color("#2d2d4e")


class AnalyticsTab(ctk.CTkFrame):
    def __init__(self, parent, db, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self._build()
        self.refresh()

    def _build(self):
        hdr = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=16)
        hdr.pack(fill="x", padx=20, pady=(20, 8))
        ctk.CTkLabel(hdr, text="📊 Performance Analytics",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color="#e94560").pack(side="left", padx=20, pady=14)
        ctk.CTkButton(hdr, text="🔄 Refresh", command=self.refresh,
                      fg_color="#2d2d4e", hover_color="#3d3d6e", width=100).pack(
            side="right", padx=16, pady=14)

        # 2x2 chart grid
        self.chart_frame = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=14)
        self.chart_frame.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        # Choke list
        self.choke_frame = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=14)
        self.choke_frame.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkLabel(self.choke_frame, text="🎯 Choke Problems (Failed or Rage Quit)",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#fc8181").pack(anchor="w", padx=16, pady=(10, 4))
        self.lbl_choke = ctk.CTkLabel(self.choke_frame, text="",
                                       font=ctk.CTkFont(size=12), text_color="#a0aec0",
                                       justify="left")
        self.lbl_choke.pack(anchor="w", padx=20, pady=(0, 10))

    def refresh(self):
        for w in self.chart_frame.winfo_children():
            w.destroy()

        fig = Figure(figsize=(11, 6), dpi=88, facecolor="#1a1a2e")

        # ── Chart 1: Accuracy vs Difficulty ───────────────────────────
        ax1 = fig.add_subplot(221)
        ax1.set_facecolor(_BG)
        rating_stats = self.db.get_success_rate_by_rating()
        if rating_stats:
            ratings = sorted(rating_stats.keys())
            rates = [
                rating_stats[r]["solved"] / rating_stats[r]["total"] * 100
                if rating_stats[r]["total"] > 0 else 0
                for r in ratings
            ]
            colors = [_GREEN if r >= 60 else _ACCENT for r in rates]
            ax1.bar([str(r) for r in ratings], rates, color=colors, width=0.6, zorder=3)
            ax1.axhline(70, color="#ffd700", linestyle="--", linewidth=1, alpha=0.5)
            ax1.set_xlabel("Rating", color=_TEXT, fontsize=9)
            ax1.set_ylabel("Accuracy %", color=_TEXT, fontsize=9)
        ax1.set_title("Accuracy vs Difficulty", color="#e2e8f0", fontsize=11)
        _style_ax(ax1)

        # ── Chart 2: Topic Heatmap ─────────────────────────────────────
        ax2 = fig.add_subplot(222)
        ax2.set_facecolor(_BG)
        tag_stats = self.db.get_tag_stats()
        if tag_stats:
            top_tags = sorted(tag_stats.items(),
                               key=lambda x: x[1]["total"], reverse=True)[:10]
            labels = [t[0][:12] for t in top_tags]
            totals = [t[1]["total"] for t in top_tags]
            solved = [t[1]["solved"] for t in top_tags]
            x = np.arange(len(labels))
            ax2.barh(x, totals, color="#2d2d4e", height=0.6, zorder=2)
            ax2.barh(x, solved, color=_GREEN, height=0.6, zorder=3)
            ax2.set_yticks(x)
            ax2.set_yticklabels(labels, color=_TEXT, fontsize=8)
            ax2.set_xlabel("Problems", color=_TEXT, fontsize=9)
        ax2.set_title("Topic Heatmap", color="#e2e8f0", fontsize=11)
        _style_ax(ax2)

        # ── Chart 3: Daily solves (30d) ────────────────────────────────
        ax3 = fig.add_subplot(223)
        ax3.set_facecolor(_BG)
        data = self.db.get_daily_solve_counts(14)
        labels3 = [d[5:] for d in data.keys()]
        vals3 = list(data.values())
        ax3.plot(labels3, vals3, color=_ACCENT, linewidth=2, marker="o",
                 markersize=5, zorder=3)
        ax3.fill_between(range(len(vals3)), vals3, alpha=0.15, color=_ACCENT)
        ax3.set_xticks(range(len(labels3)))
        ax3.set_xticklabels(labels3, rotation=45, fontsize=7)
        ax3.set_xlabel("Date", color=_TEXT, fontsize=9)
        ax3.set_ylabel("Solved", color=_TEXT, fontsize=9)
        ax3.set_title("Solve History (14d)", color="#e2e8f0", fontsize=11)
        _style_ax(ax3)

        # ── Chart 4: Status pie ────────────────────────────────────────
        ax4 = fig.add_subplot(224)
        ax4.set_facecolor(_BG)
        all_problems = self.db.get_all_problems()
        status_counts: dict = {}
        for p in all_problems:
            s = p.get("status", "unsolved")
            status_counts[s] = status_counts.get(s, 0) + 1
        if status_counts:
            labels4 = list(status_counts.keys())
            sizes = list(status_counts.values())
            colors4 = [
                _GREEN if l == "solved"
                else _ACCENT if l == "rage_quit"
                else "#63b3ed" if l == "attempting"
                else "#4a5568"
                for l in labels4
            ]
            ax4.pie(sizes, labels=labels4, colors=colors4,
                    autopct="%1.0f%%", textprops={"color": "#e2e8f0", "fontsize": 9},
                    startangle=90)
        ax4.set_title("Problem Status", color="#e2e8f0", fontsize=11)

        fig.tight_layout(pad=2.0)

        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        # Choke problems
        choke = [p for p in all_problems if p.get("status") in ("failed", "rage_quit")]
        if choke:
            lines = [
                f"  {p['id']}  [{p['status']}]  rating: {p.get('rating','?')}  "
                f"tags: {p.get('tags','')[:40]}"
                for p in choke[:8]
            ]
            self.lbl_choke.configure(text="\n".join(lines))
        else:
            self.lbl_choke.configure(text="  No choke problems yet. Keep going! 💪")
