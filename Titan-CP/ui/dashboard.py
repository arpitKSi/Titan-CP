"""
Titan-CP — Focus Dashboard Tab
Shows current topic, daily goal, streak, weakest topic, and 7-day chart.
"""

import customtkinter as ctk
import tkinter as tk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime


class DashboardTab(ctk.CTkFrame):
    def __init__(self, parent, db, recommender, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self.recommender = recommender
        self._build()
        self.refresh()

    def _build(self):
        # ── Top stats row ──────────────────────────────────────────────
        self.stats_frame = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=16)
        self.stats_frame.pack(fill="x", padx=20, pady=(20, 10))

        # Title
        ctk.CTkLabel(
            self.stats_frame,
            text="⚡ Focus Dashboard",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#e94560",
        ).pack(anchor="w", padx=20, pady=(16, 4))

        # Stat cards row
        self.cards_frame = ctk.CTkFrame(self.stats_frame, fg_color="transparent")
        self.cards_frame.pack(fill="x", padx=16, pady=(0, 16))

        self.lbl_topic = self._stat_card(self.cards_frame, "📚 Current Topic", "—")
        self.lbl_goal = self._stat_card(self.cards_frame, "🎯 Daily Goal", "—")
        self.lbl_streak = self._stat_card(self.cards_frame, "🔥 Streak", "—")
        self.lbl_weakest = self._stat_card(self.cards_frame, "⚠️ Weakest Topic", "—")
        self.lbl_momentum = self._stat_card(self.cards_frame, "💎 Momentum", "—")

        # ── Middle row ─────────────────────────────────────────────────
        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        mid.columnconfigure(0, weight=3)
        mid.columnconfigure(1, weight=2)

        # 7-day chart
        chart_frame = ctk.CTkFrame(mid, fg_color="#1a1a2e", corner_radius=16)
        chart_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=0)
        ctk.CTkLabel(
            chart_frame,
            text="📈 7-Day Performance",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#e2e8f0",
        ).pack(anchor="w", padx=16, pady=(14, 0))
        self.chart_canvas_frame = ctk.CTkFrame(chart_frame, fg_color="transparent")
        self.chart_canvas_frame.pack(fill="both", expand=True, padx=8, pady=8)

        # Right panel: daily plan + revision reminders
        right = ctk.CTkFrame(mid, fg_color="#1a1a2e", corner_radius=16)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(
            right,
            text="📋 Daily Plan",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#e2e8f0",
        ).pack(anchor="w", padx=16, pady=(14, 0))
        self.daily_plan_text = ctk.CTkTextbox(
            right,
            fg_color="#0f0f23",
            text_color="#a0aec0",
            font=ctk.CTkFont(size=13),
            wrap="word",
            corner_radius=10,
        )
        self.daily_plan_text.pack(fill="both", expand=True, padx=12, pady=(6, 12))

        # ── Session list ───────────────────────────────────────────────
        sess_frame = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=16)
        sess_frame.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkLabel(
            sess_frame,
            text="🕐 Today's Sessions",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#e2e8f0",
        ).pack(anchor="w", padx=16, pady=(14, 4))
        self.session_text = ctk.CTkTextbox(
            sess_frame,
            height=100,
            fg_color="#0f0f23",
            text_color="#a0aec0",
            font=ctk.CTkFont(size=12),
        )
        self.session_text.pack(fill="x", padx=12, pady=(0, 12))

    def _stat_card(self, parent, label: str, value: str):
        card = ctk.CTkFrame(parent, fg_color="#0f0f23", corner_radius=12)
        card.pack(side="left", fill="both", expand=True, padx=6, pady=8)
        ctk.CTkLabel(card, text=label, font=ctk.CTkFont(size=11), text_color="#718096").pack(
            anchor="w", padx=12, pady=(10, 0)
        )
        lbl = ctk.CTkLabel(
            card, text=value, font=ctk.CTkFont(size=17, weight="bold"), text_color="#e94560"
        )
        lbl.pack(anchor="w", padx=12, pady=(2, 10))
        return lbl

    def refresh(self):
        """Reload all data from DB."""
        plan = self.recommender.get_daily_plan()
        streak = self.db.update_streak()
        today_sessions = self.db.get_sessions_today()
        solved_today = sum(1 for s in today_sessions if s["result"] == "solved")
        daily_goal = int(self.db.get_setting("daily_goal", "5"))
        weakest = self.db.get_weakest_topic()

        momentum = "🔥" * min(streak, 7) if streak else "❄️"

        self.lbl_topic.configure(text=plan["topic"])
        self.lbl_goal.configure(text=f"{solved_today}/{daily_goal}")
        self.lbl_streak.configure(text=f"{streak} days")
        self.lbl_weakest.configure(text=weakest)
        self.lbl_momentum.configure(text=momentum[:10] or "❄️")

        # Daily plan text
        self.daily_plan_text.configure(state="normal")
        self.daily_plan_text.delete("1.0", "end")
        plan_text = (
            f"Day {plan['day']} — {plan['topic']}\n\n"
            f"Rating Range: {plan['rating_range'][0]}–{plan['rating_range'][1]}\n"
            f"Success Rate: {plan['success_rate']*100:.0f}%\n\n"
            f"{plan['suggestion']}\n\n"
            f"📌 {plan['revision_count']} revision(s) due today.\n\n"
            f"Tags to focus:\n  {', '.join(plan['tags']) if plan['tags'] else 'Mixed'}"
        )
        self.daily_plan_text.insert("end", plan_text)
        self.daily_plan_text.configure(state="disabled")

        # Sessions
        self.session_text.configure(state="normal")
        self.session_text.delete("1.0", "end")
        if not today_sessions:
            self.session_text.insert("end", "  No sessions yet today. Start solving!")
        else:
            for s in today_sessions:
                icon = "✅" if s["result"] == "solved" else "❌" if s["result"] == "failed" else "⏳"
                self.session_text.insert(
                    "end",
                    f"  {icon}  {s['problem_id']}  [{s['result']}]  started {s['start_time'][:16]}\n",
                )
        self.session_text.configure(state="disabled")

        # Chart
        self._draw_chart()

    def _draw_chart(self):
        # Clear old chart
        for widget in self.chart_canvas_frame.winfo_children():
            widget.destroy()

        data = self.db.get_daily_solve_counts(7)
        labels = [d[5:] for d in data.keys()]   # MM-DD
        values = list(data.values())

        fig = Figure(figsize=(5, 2.6), dpi=90, facecolor="#0f0f23")
        ax = fig.add_subplot(111)
        ax.set_facecolor("#0f0f23")
        colors = ["#e94560" if v > 0 else "#2d2d4e" for v in values]
        bars = ax.bar(labels, values, color=colors, width=0.6, zorder=3)
        ax.set_ylim(0, max(max(values, default=1) + 1, 5))
        ax.tick_params(colors="#a0aec0", labelsize=9)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        for spine in ["bottom", "left"]:
            ax.spines[spine].set_color("#2d2d4e")
        ax.yaxis.label.set_color("#a0aec0")
        ax.xaxis.label.set_color("#a0aec0")
        fig.tight_layout(pad=0.5)

        canvas = FigureCanvasTkAgg(fig, master=self.chart_canvas_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
