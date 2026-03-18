"""
Titan-CP — Live Solver Tab
Core problem-solving interface: timer, observations, code viewer, test console.
"""

import customtkinter as ctk
import tkinter as tk
import threading
import time
import json


class LiveSolverTab(ctk.CTkFrame):
    def __init__(self, parent, db, cf_manager, github_sync, code_runner, scheduler,
                 recommender, file_watcher_queue, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self.cf = cf_manager
        self.github_sync = github_sync
        self.code_runner = code_runner
        self.scheduler = scheduler
        self.recommender = recommender
        self.fw_queue = file_watcher_queue

        self._problem = None
        self._session_id = None
        self._timer_running = False
        self._elapsed = 0
        self._test_cases = []
        self._hint_idx = 0
        self._stuck_hints = []

        self._build()
        self._poll_file_watcher()

    # ─────────────────────────────────────────────────────────────────
    #  Layout
    # ─────────────────────────────────────────────────────────────────

    def _build(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=16)
        hdr.pack(fill="x", padx=20, pady=(20, 6))

        ctk.CTkLabel(hdr, text="⚡ Live Solver",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color="#e94560").pack(side="left", padx=20, pady=14)

        # Timer
        self.lbl_timer = ctk.CTkLabel(hdr, text="00:00",
                                      font=ctk.CTkFont(size=28, weight="bold"),
                                      text_color="#48bb78")
        self.lbl_timer.pack(side="right", padx=20)

        # Problem load row
        load_row = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=12)
        load_row.pack(fill="x", padx=20, pady=(0, 6))

        self.entry_pid = ctk.CTkEntry(load_row, placeholder_text="Problem ID (e.g. 1900D)",
                                       width=220, font=ctk.CTkFont(size=14))
        self.entry_pid.pack(side="left", padx=(16, 8), pady=12)

        ctk.CTkButton(load_row, text="Fetch & Start", command=self._fetch_and_start,
                      fg_color="#e94560", hover_color="#c53030", width=130).pack(side="left", padx=4)
        ctk.CTkButton(load_row, text="⏱ Reset Timer", command=self._reset_timer,
                      fg_color="#2d2d4e", hover_color="#3d3d6e", width=120).pack(side="left", padx=4)

        self.lbl_pid_info = ctk.CTkLabel(load_row, text="",
                                          font=ctk.CTkFont(size=12), text_color="#a0aec0")
        self.lbl_pid_info.pack(side="left", padx=12)

        # ── Main 3-column body ─────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=(0, 6))
        body.columnconfigure(0, weight=5)
        body.columnconfigure(1, weight=5)
        body.columnconfigure(2, weight=3)

        # LEFT: observations + learnings
        left = ctk.CTkFrame(body, fg_color="#1a1a2e", corner_radius=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self._section_label(left, "📝 Live Observations")
        self.txt_obs = self._textarea(left, height=200)
        self._section_label(left, "🧠 Learnings / Key Insight")
        self.txt_learn = self._textarea(left, height=120)

        # MID: code viewer
        mid = ctk.CTkFrame(body, fg_color="#1a1a2e", corner_radius=14)
        mid.grid(row=0, column=1, sticky="nsew", padx=5)
        self._section_label(mid, "💻 Code (synced from Neovim)")
        self.txt_code = ctk.CTkTextbox(mid, fg_color="#0d1117", text_color="#c9d1d9",
                                        font=ctk.CTkFont(family="Consolas", size=12),
                                        corner_radius=8, wrap="none")
        self.txt_code.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # RIGHT: meta + test console
        right = ctk.CTkFrame(body, fg_color="#1a1a2e", corner_radius=14)
        right.grid(row=0, column=2, sticky="nsew", padx=(5, 0))
        self._section_label(right, "🧪 Test Console")
        self.txt_test_in = ctk.CTkTextbox(right, height=80, fg_color="#0d1117",
                                           text_color="#c9d1d9",
                                           font=ctk.CTkFont(family="Consolas", size=11))
        self.txt_test_in.pack(fill="x", padx=10)
        ctk.CTkLabel(right, text="Input ↑   Output ↓",
                     font=ctk.CTkFont(size=10), text_color="#718096").pack(anchor="w", padx=12)
        self.txt_test_out = ctk.CTkTextbox(right, height=100, fg_color="#0d1117",
                                            text_color="#c9d1d9",
                                            font=ctk.CTkFont(family="Consolas", size=11))
        self.txt_test_out.pack(fill="x", padx=10, pady=(0, 6))

        self.lbl_test_status = ctk.CTkLabel(right, text="",
                                             font=ctk.CTkFont(size=13, weight="bold"),
                                             text_color="#48bb78")
        self.lbl_test_status.pack(padx=12, pady=2)

        # Stuck hints
        self._section_label(right, "💡 Stuck? Hints")
        self.lbl_hint = ctk.CTkLabel(right, text="",
                                      font=ctk.CTkFont(size=12), text_color="#ffd700",
                                      wraplength=200, justify="left")
        self.lbl_hint.pack(fill="x", padx=14, pady=(0, 6))

        # Mistake capture
        self._section_label(right, "❌ Mistake Type")
        self.mistake_var = ctk.StringVar(value="Logic")
        for mt in ["Logic", "Implementation", "Concept Gap", "Panic"]:
            ctk.CTkRadioButton(right, text=mt, variable=self.mistake_var, value=mt,
                               text_color="#a0aec0", font=ctk.CTkFont(size=12)).pack(
                anchor="w", padx=16, pady=1)

        self._section_label(right, "🔎 Root Cause")
        self.entry_cause = ctk.CTkEntry(right, placeholder_text="What went wrong?",
                                        font=ctk.CTkFont(size=12))
        self.entry_cause.pack(fill="x", padx=10, pady=(0, 6))

        # ── Action buttons ─────────────────────────────────────────────
        btns = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=12)
        btns.pack(fill="x", padx=20, pady=(0, 16))

        self._btn(btns, "✅ Submit & Sync (Ctrl+↵)", self._submit_sync,
                  "#e94560", "#c53030")
        self._btn(btns, "▶ Run Tests", self._run_tests, "#2b6cb0", "#1a4a8a")
        self._btn(btns, "💡 Hint (Ctrl+H)", self._next_hint, "#744210", "#5a3310")
        self._btn(btns, "😤 Rage Quit", self._rage_quit, "#4a0e0e", "#3a0a0a")
        self._btn(btns, "🆕 New Problem (Ctrl+N)", self._new_problem, "#1a3a2a", "#0e2a1a")

    # ─────────────────────────────────────────────────────────────────
    #  Helpers
    # ─────────────────────────────────────────────────────────────────

    def _section_label(self, parent, text):
        ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=12, weight="bold"),
                     text_color="#718096").pack(anchor="w", padx=14, pady=(10, 2))

    def _textarea(self, parent, height=150):
        box = ctk.CTkTextbox(parent, height=height, fg_color="#0d1117",
                              text_color="#c9d1d9", font=ctk.CTkFont(size=13),
                              corner_radius=8, wrap="word")
        box.pack(fill="x", padx=10, pady=(0, 6))
        return box

    def _btn(self, parent, text, cmd, fg, hover):
        ctk.CTkButton(parent, text=text, command=cmd, fg_color=fg, hover_color=hover,
                      font=ctk.CTkFont(size=13, weight="bold"), height=36).pack(
            side="left", padx=6, pady=8)

    def _set_code(self, code: str):
        self.txt_code.configure(state="normal")
        self.txt_code.delete("1.0", "end")
        self.txt_code.insert("end", code)

    def _get_code(self) -> str:
        return self.txt_code.get("1.0", "end").strip()

    # ─────────────────────────────────────────────────────────────────
    #  Timer
    # ─────────────────────────────────────────────────────────────────

    def _start_timer(self):
        self._timer_running = True
        self._elapsed = 0
        self._tick()

    def _tick(self):
        if self._timer_running:
            mins, secs = divmod(self._elapsed, 60)
            self.lbl_timer.configure(text=f"{mins:02d}:{secs:02d}")
            self._elapsed += 1
            self.after(1000, self._tick)

    def _reset_timer(self):
        self._timer_running = False
        self._elapsed = 0
        self.lbl_timer.configure(text="00:00")

    # ─────────────────────────────────────────────────────────────────
    #  Load problem
    # ─────────────────────────────────────────────────────────────────

    def _fetch_and_start(self):
        pid = self.entry_pid.get().strip().upper()
        if not pid:
            return
        self.lbl_pid_info.configure(text="⏳ Fetching...", text_color="#ffd700")
        self._reset_timer()
        self._start_timer()

        def _worker():
            # Parse contest ID and index from e.g. "1900D"
            contest_id = "".join(c for c in pid if c.isdigit())
            index = "".join(c for c in pid if c.isalpha())
            meta = self.cf.fetch_problem(contest_id, index) if (contest_id and index) else None

            self.db.upsert_problem(
                pid,
                rating=meta["rating"] if meta else 0,
                tags=meta["tags"] if meta else "",
                status="attempting",
                url=f"https://codeforces.com/problemset/problem/{contest_id}/{index}",
            )
            self._problem = self.db.get_problem(pid)
            self._session_id = self.db.start_session(pid)
            self._test_cases = []
            self._hint_idx = 0
            self._stuck_hints = self.recommender.get_stuck_hints(
                self._problem.get("tags", ""))

            # Setup workspace
            ws = self.db.get_setting("workspace_path", "workspace")
            import os
            ws_dir = os.path.join(ws, pid)
            self.code_runner.workspace_dir = ws_dir
            code_path = self.code_runner.setup_workspace(pid)
            with open(code_path, "r", encoding="utf-8", errors="replace") as f:
                code = f.read()

            import file_watcher
            file_watcher.start_watching(code_path)

            info = f"✅ {pid}  |  Rating: {meta['rating'] if meta else '?'}  |  Tags: {meta['tags'] if meta else '?'}"
            self.after(0, lambda: self._on_problem_loaded(code, info))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_problem_loaded(self, code: str, info: str):
        self._set_code(code)
        self.lbl_pid_info.configure(text=info, text_color="#48bb78")
        self.txt_obs.delete("1.0", "end")
        self.txt_learn.delete("1.0", "end")
        self.lbl_hint.configure(text="")

    def load_from_companion(self, data: dict):
        """Called when Competitive Companion sends a problem."""
        pid = data.get("problem_id", "UNKNOWN")
        self.entry_pid.delete(0, "end")
        self.entry_pid.insert(0, pid)
        test_cases_json = data.get("test_cases", "[]")
        try:
            self._test_cases = json.loads(test_cases_json)
        except Exception:
            self._test_cases = []
        self._fetch_and_start()

    # ─────────────────────────────────────────────────────────────────
    #  Actions
    # ─────────────────────────────────────────────────────────────────

    def _run_tests(self):
        code = self._get_code()
        if not code.strip():
            self._show_test_result("❌ No code to run.", "#e94560")
            return
        if not self._test_cases:
            # Try to parse from input textbox
            raw = self.txt_test_in.get("1.0", "end").strip()
            if raw:
                self._test_cases = [{"input": raw, "output": ""}]

        self._show_test_result("⏳ Compiling...", "#ffd700")

        def _on_result(res):
            if res["compile_error"]:
                self.after(0, lambda: self._show_test_result(
                    f"❌ Compile Error:\n{res['compile_error']}", "#e94560"))
                return
            results = res["results"]
            if not results:
                self.after(0, lambda: self._show_test_result("⚠️ No test cases.", "#ffd700"))
                return
            passed = sum(1 for r in results if r["passed"])
            total = len(results)

            out_lines = []
            for r in results:
                icon = "✅" if r["passed"] else "❌"
                out_lines.append(
                    f"{icon} TC#{r['index']}  [{r['time']*1000:.0f}ms]\n"
                    f"   Expected: {r['expected'][:60]}\n"
                    f"   Got:      {r['actual'][:60]}"
                    + (f"\n   Error:    {r['error']}" if r["error"] else "")
                )
            summary = f"{'✅' if passed==total else '❌'} {passed}/{total} passed"
            full = summary + "\n\n" + "\n\n".join(out_lines)
            color = "#48bb78" if passed == total else "#e94560"
            self.after(0, lambda: self._show_test_result(full, color))

        self.code_runner.compile_and_test(code, self._test_cases, on_result=_on_result)

    def _show_test_result(self, text: str, color: str):
        self.txt_test_out.configure(state="normal")
        self.txt_test_out.delete("1.0", "end")
        self.txt_test_out.insert("end", text)
        self.lbl_test_status.configure(text="", text_color=color)

    def _next_hint(self):
        if not self._stuck_hints:
            self._stuck_hints = self.recommender.get_stuck_hints("")
        idx = self._hint_idx % len(self._stuck_hints)
        self.lbl_hint.configure(text=f"💡 {self._stuck_hints[idx]}")
        self._hint_idx += 1

    def _submit_sync(self):
        if not self._problem:
            return
        pid = self._problem["id"]
        obs = self.txt_obs.get("1.0", "end").strip()
        learn = self.txt_learn.get("1.0", "end").strip()
        code = self._get_code()
        mt = self.mistake_var.get()
        cause = self.entry_cause.get().strip()

        # Update DB
        self.db.upsert_problem(pid, observations=obs, learnings=learn,
                               code=code, mistake_type=mt, status="solved",
                               time_spent=self._elapsed)
        if self._session_id:
            self.db.end_session(self._session_id, "solved")

        # Add to mistake vault
        if mt and cause:
            self.db.add_mistake(pid, mt, cause)
        # Schedule revision
        self.scheduler.schedule(pid, mt)
        # Streak
        self.db.update_streak()

        # GitHub sync
        problem_data = self.db.get_problem(pid)
        pat = self.db.get_setting("github_pat", "")
        repo = self.db.get_setting("github_repo", "")
        if pat and repo:
            self.github_sync.pat = pat
            self.github_sync.repo_name = repo
            self.github_sync.sync_problem(
                problem_data,
                on_done=lambda msg: self.after(0, lambda: self.lbl_pid_info.configure(
                    text=msg, text_color="#48bb78")),
                on_error=lambda msg: self.after(0, lambda: self.lbl_pid_info.configure(
                    text=msg, text_color="#e94560")),
            )
        else:
            self.lbl_pid_info.configure(text="✅ Saved locally (GitHub not configured)",
                                         text_color="#ffd700")

        self._timer_running = False

    def _rage_quit(self):
        if not self._problem:
            return
        pid = self._problem["id"]
        self.db.upsert_problem(pid, status="rage_quit")
        if self._session_id:
            self.db.end_session(self._session_id, "rage_quit")
        self.db.add_mistake(pid, "Panic", "Rage quit — forced revisit scheduled", reattempt_days=2)
        self.scheduler.schedule(pid, "Panic")
        self._timer_running = False
        self.lbl_pid_info.configure(
            text=f"🔴 Rage quit logged for {pid}. Revisit in 2 days.",
            text_color="#e94560")

    def _new_problem(self):
        self._timer_running = False
        self._elapsed = 0
        self.lbl_timer.configure(text="00:00")
        self.entry_pid.delete(0, "end")
        self.lbl_pid_info.configure(text="")
        self.txt_obs.delete("1.0", "end")
        self.txt_learn.delete("1.0", "end")
        self._set_code("")
        self.txt_test_in.delete("1.0", "end")
        self.txt_test_out.delete("1.0", "end")
        self.lbl_hint.configure(text="")
        self.entry_cause.delete(0, "end")
        self._problem = None
        self._session_id = None
        self._test_cases = []

    # ─────────────────────────────────────────────────────────────────
    #  File watcher polling
    # ─────────────────────────────────────────────────────────────────

    def _poll_file_watcher(self):
        try:
            while not self.fw_queue.empty():
                event = self.fw_queue.get_nowait()
                code = event.get("code", "")
                self._set_code(code)
        except Exception:
            pass
        self.after(500, self._poll_file_watcher)
