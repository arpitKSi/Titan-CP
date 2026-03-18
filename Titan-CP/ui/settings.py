"""
Titan-CP — Settings Tab
Saves all configuration to SQLite settings table.
"""

import customtkinter as ctk
import threading


class SettingsTab(ctk.CTkFrame):
    def __init__(self, parent, db, github_sync, cf_manager, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self.github_sync = github_sync
        self.cf = cf_manager
        self._build()
        self._load()

    def _build(self):
        canvas = ctk.CTkScrollableFrame(self, fg_color="transparent")
        canvas.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(canvas, text="⚙️ Settings",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color="#e94560").pack(anchor="w", pady=(0, 16))

        self._section = {}

        def section(parent, title):
            f = ctk.CTkFrame(parent, fg_color="#1a1a2e", corner_radius=14)
            f.pack(fill="x", pady=(0, 12))
            ctk.CTkLabel(f, text=title,
                         font=ctk.CTkFont(size=14, weight="bold"),
                         text_color="#e2e8f0").pack(anchor="w", padx=16, pady=(12, 4))
            return f

        def field(parent, label, key, placeholder="", show="", width=360):
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(row, text=label, width=160, anchor="e",
                         font=ctk.CTkFont(size=13), text_color="#a0aec0").pack(side="left", padx=(0, 10))
            entry = ctk.CTkEntry(row, width=width, placeholder_text=placeholder,
                                  show=show, font=ctk.CTkFont(size=13))
            entry.pack(side="left")
            self._section[key] = entry
            return entry

        # GitHub
        gh = section(canvas, "🔗 GitHub Integration")
        field(gh, "Personal Access Token", "github_pat", placeholder="github_pat_…", show="•")

        # Split username + repo into two fields to avoid confusion
        repo_row = ctk.CTkFrame(gh, fg_color="transparent")
        repo_row.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(repo_row, text="GitHub Username", width=160, anchor="e",
                     font=ctk.CTkFont(size=13), text_color="#a0aec0").pack(side="left", padx=(0, 10))
        self._gh_username = ctk.CTkEntry(repo_row, width=160, placeholder_text="arpitKSi",
                                          font=ctk.CTkFont(size=13))
        self._gh_username.pack(side="left", padx=(0, 8))
        ctk.CTkLabel(repo_row, text="/", font=ctk.CTkFont(size=16, weight="bold"),
                     text_color="#718096").pack(side="left", padx=(0, 8))
        self._gh_reponame = ctk.CTkEntry(repo_row, width=160, placeholder_text="CP-Logs",
                                          font=ctk.CTkFont(size=13))
        self._gh_reponame.pack(side="left")

        self.lbl_repo_hint = ctk.CTkLabel(gh, text="",
                                           font=ctk.CTkFont(size=11), text_color="#718096")
        self.lbl_repo_hint.pack(anchor="w", padx=188, pady=(0, 4))

        # Bind to update hint label as user types
        def _update_hint(*_):
            u = self._gh_username.get().strip()
            r = self._gh_reponame.get().strip()
            if u and r:
                self.lbl_repo_hint.configure(text=f"Will connect to: {u}/{r}")
            else:
                self.lbl_repo_hint.configure(text="")
        self._gh_username.bind("<KeyRelease>", _update_hint)
        self._gh_reponame.bind("<KeyRelease>", _update_hint)

        self.lbl_gh_status = ctk.CTkLabel(gh, text="",
                                           font=ctk.CTkFont(size=12),
                                           text_color="#48bb78", wraplength=500, justify="left")
        self.lbl_gh_status.pack(anchor="w", padx=16, pady=(2, 0))
        ctk.CTkButton(gh, text="🔌 Test Connection", command=self._test_github,
                      fg_color="#2b6cb0", hover_color="#1a4a8a", width=160).pack(
            anchor="w", padx=16, pady=(4, 12))

        # Codeforces
        cf = section(canvas, "🏆 Codeforces")
        field(cf, "Handle", "cf_handle", placeholder="tourist")

        # Training
        tr = section(canvas, "🎯 Training Parameters")
        field(tr, "Daily Problem Goal", "daily_goal", placeholder="5", width=80)
        field(tr, "Min Rating", "min_rating", placeholder="1200", width=80)
        field(tr, "Max Rating", "max_rating", placeholder="2100", width=80)

        # Workspace
        ws = section(canvas, "📁 Workspace")
        field(ws, "Workspace Path", "workspace_path",
              placeholder="C:/Titan-CP/workspace", width=400)

        # Save button
        btn_row = ctk.CTkFrame(canvas, fg_color="transparent")
        btn_row.pack(anchor="w", pady=(8, 0))
        ctk.CTkButton(btn_row, text="💾 Save Settings (Ctrl+S)", command=self._save,
                      fg_color="#e94560", hover_color="#c53030", height=40,
                      font=ctk.CTkFont(size=14, weight="bold"), width=240).pack(side="left")
        self.lbl_saved = ctk.CTkLabel(btn_row, text="",
                                       font=ctk.CTkFont(size=13), text_color="#48bb78")
        self.lbl_saved.pack(side="left", padx=16)

    def _load(self):
        for key, entry in self._section.items():
            val = self.db.get_setting(key, "")
            entry.delete(0, "end")
            entry.insert(0, val)
        # Populate split username/repo fields from saved github_repo (format: user/repo)
        saved_repo = self.db.get_setting("github_repo", "")
        if "/" in saved_repo:
            parts = saved_repo.split("/", 1)
            self._gh_username.delete(0, "end")
            self._gh_username.insert(0, parts[0])
            self._gh_reponame.delete(0, "end")
            self._gh_reponame.insert(0, parts[1])
        # Update the hint label
        u = self._gh_username.get().strip()
        r = self._gh_reponame.get().strip()
        if u and r:
            self.lbl_repo_hint.configure(text=f"Will connect to: {u}/{r}")

    def _save(self):
        for key, entry in self._section.items():
            val = entry.get().strip()
            self.db.set_setting(key, val)
        # Combine split fields into github_repo (username/reponame)
        username = self._gh_username.get().strip()
        reponame = self._gh_reponame.get().strip()
        if username and reponame:
            self.db.set_setting("github_repo", f"{username}/{reponame}")
        # Apply to live objects
        self.cf.handle = self.db.get_setting("cf_handle", "")
        self.lbl_saved.configure(text="Saved!", text_color="#48bb78")
        self.after(2500, lambda: self.lbl_saved.configure(text=""))

    def _test_github(self):
        # Auto-save first
        self._save()
        pat = self._section["github_pat"].get().strip()
        username = self._gh_username.get().strip()
        reponame = self._gh_reponame.get().strip()
        repo = f"{username}/{reponame}" if (username and reponame) else ""

        if not pat:
            self.lbl_gh_status.configure(text="Enter your PAT first.", text_color="#e94560")
            return
        if not username or not reponame:
            self.lbl_gh_status.configure(
                text="Enter GitHub Username AND Repo Name (e.g. arpitKSi / CP-Logs).",
                text_color="#e94560")
            return

        self.lbl_gh_status.configure(text=f"Testing {repo}...", text_color="#ffd700")

        def _worker():
            self.github_sync.pat = pat
            self.github_sync.repo_name = repo
            ok, msg = self.github_sync.test_connection()
            color = "#48bb78" if ok else "#e94560"
            self.after(0, lambda: self.lbl_gh_status.configure(text=msg, text_color=color))

        threading.Thread(target=_worker, daemon=True).start()
