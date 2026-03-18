"""
Titan-CP — Error Vault Tab
Tracks all mistakes with repeat detection.
"""

import customtkinter as ctk
import tkinter as tk
import datetime


class ErrorVaultTab(ctk.CTkFrame):
    def __init__(self, parent, db, scheduler, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self.scheduler = scheduler
        self._build()
        self.refresh()

    def _build(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=16)
        hdr.pack(fill="x", padx=20, pady=(20, 8))
        ctk.CTkLabel(hdr, text="❌ Error Vault",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color="#e94560").pack(side="left", padx=20, pady=14)
        ctk.CTkButton(hdr, text="🔄 Refresh", command=self.refresh,
                      fg_color="#2d2d4e", hover_color="#3d3d6e", width=100).pack(
            side="right", padx=16, pady=14)
        ctk.CTkButton(hdr, text="➕ Add Mistake", command=self._show_add_form,
                      fg_color="#e94560", hover_color="#c53030", width=130).pack(
            side="right", padx=4)

        # Add form (initially hidden)
        self.form_frame = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=12)
        # NOT packed yet

        self._build_form(self.form_frame)

        # Repeat detector banner
        self.banner = ctk.CTkFrame(self, fg_color="#4a0e0e", corner_radius=10)
        self.lbl_banner = ctk.CTkLabel(self.banner, text="",
                                        font=ctk.CTkFont(size=13), text_color="#fc8181",
                                        wraplength=900)
        self.lbl_banner.pack(padx=16, pady=8)

        # Main list
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="#1a1a2e", corner_radius=14)
        self.scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def _build_form(self, parent):
        ctk.CTkLabel(parent, text="Add Mistake Entry",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color="#e2e8f0").grid(row=0, column=0, columnspan=4,
                                                padx=16, pady=(12, 4), sticky="w")

        ctk.CTkLabel(parent, text="Problem ID:", text_color="#a0aec0").grid(
            row=1, column=0, padx=(16, 4), pady=6, sticky="e")
        self.form_pid = ctk.CTkEntry(parent, width=100)
        self.form_pid.grid(row=1, column=1, padx=4, pady=6, sticky="w")

        ctk.CTkLabel(parent, text="Type:", text_color="#a0aec0").grid(
            row=1, column=2, padx=(12, 4), sticky="e")
        self.form_type = ctk.CTkComboBox(
            parent, values=["Logic", "Implementation", "Concept Gap", "Panic"], width=140)
        self.form_type.grid(row=1, column=3, padx=(4, 12), sticky="w")

        ctk.CTkLabel(parent, text="Cause:", text_color="#a0aec0").grid(
            row=2, column=0, padx=(16, 4), pady=6, sticky="e")
        self.form_cause = ctk.CTkEntry(parent, width=280, placeholder_text="What went wrong?")
        self.form_cause.grid(row=2, column=1, columnspan=2, padx=4, sticky="ew")

        ctk.CTkLabel(parent, text="Fix:", text_color="#a0aec0").grid(
            row=3, column=0, padx=(16, 4), pady=6, sticky="e")
        self.form_fix = ctk.CTkEntry(parent, width=280, placeholder_text="How to fix it?")
        self.form_fix.grid(row=3, column=1, columnspan=2, padx=4, sticky="ew")

        ctk.CTkButton(parent, text="Save", command=self._save_mistake,
                      fg_color="#48bb78", hover_color="#38a169", width=80).grid(
            row=3, column=3, padx=(8, 16), pady=6)

    def _show_add_form(self):
        if self.form_frame.winfo_ismapped():
            self.form_frame.pack_forget()
        else:
            self.form_frame.pack(fill="x", padx=20, pady=(0, 8))

    def _save_mistake(self):
        pid = self.form_pid.get().strip().upper()
        mtype = self.form_type.get()
        cause = self.form_cause.get().strip()
        fix = self.form_fix.get().strip()
        if not pid:
            return
        self.db.add_mistake(pid, mtype, cause, fix)
        self.scheduler.schedule(pid, mtype)
        self.form_pid.delete(0, "end")
        self.form_cause.delete(0, "end")
        self.form_fix.delete(0, "end")
        self.form_frame.pack_forget()
        self.refresh()

    def refresh(self):
        # Clear list
        for w in self.scroll.winfo_children():
            w.destroy()

        mistakes = self.db.get_all_mistakes()
        repeats = self.db.get_repeat_mistakes(threshold=2)

        # Repeat banner
        if repeats:
            pids = ", ".join(m["problem_id"] for m in repeats[:5])
            self.lbl_banner.configure(
                text=f"🔁 Repeat Mistake Detector — You've made the same mistake multiple times on: {pids}")
            self.banner.pack(fill="x", padx=20, pady=(0, 8))
        else:
            self.banner.pack_forget()

        if not mistakes:
            ctk.CTkLabel(self.scroll, text="No mistakes logged yet. Keep going! 💪",
                         font=ctk.CTkFont(size=14), text_color="#718096").pack(pady=40)
            return

        # Column headers
        hrow = ctk.CTkFrame(self.scroll, fg_color="#0f0f23", corner_radius=8)
        hrow.pack(fill="x", padx=6, pady=(4, 2))
        for col, w, t in [
            (0, 80, "Problem"), (1, 120, "Type"), (2, 60, "Repeats"),
            (3, 200, "Cause"), (4, 200, "Fix Strategy"), (5, 100, "Revisit"),
        ]:
            ctk.CTkLabel(hrow, text=t, width=w,
                         font=ctk.CTkFont(size=11, weight="bold"),
                         text_color="#718096").pack(side="left", padx=6, pady=6)

        for m in mistakes:
            is_repeat = m["repeat_count"] >= 2
            bg = "#3a0a0a" if is_repeat else "#0f0f23"
            row = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=8)
            row.pack(fill="x", padx=6, pady=2)

            type_colors = {
                "Logic": "#ffd700", "Implementation": "#63b3ed",
                "Concept Gap": "#e94560", "Panic": "#fc8181",
            }
            tc = type_colors.get(m["type"], "#a0aec0")

            for val, w, color in [
                (m["problem_id"], 80, "#e2e8f0"),
                (m["type"], 120, tc),
                (str(m["repeat_count"]) + ("🔁" if is_repeat else ""), 60, "#fc8181" if is_repeat else "#a0aec0"),
                (m["description"][:40] or "—", 200, "#a0aec0"),
                (m["fix_strategy"][:40] or "—", 200, "#a0aec0"),
                (m["reattempt_date"] or "—", 100, "#48bb78"),
            ]:
                ctk.CTkLabel(row, text=val, width=w,
                             font=ctk.CTkFont(size=12), text_color=color,
                             anchor="w").pack(side="left", padx=6, pady=7)
