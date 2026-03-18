"""
Titan-CP — Main App Window
CustomTkinter root window with sidebar navigation and keyboard shortcuts.
"""

import customtkinter as ctk
import tkinter as tk
import threading
import queue

# Services
import companion_listener
import file_watcher
from core.database import Database
from core.cf_manager import CFManager
from core.github_sync import GitHubSync
from core.scheduler import Scheduler
from core.recommender import Recommender
from code_runner import CodeRunner

# UI Tabs
from ui.dashboard import DashboardTab
from ui.live_solver import LiveSolverTab
from ui.curriculum import CurriculumTab
from ui.templates import TemplatesTab
from ui.error_vault import ErrorVaultTab
from ui.analytics import AnalyticsTab
from ui.settings import SettingsTab


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

SIDEBAR_ITEMS = [
    ("🔥", "Dashboard"),
    ("⚡", "Live Solver"),
    ("🧩", "Curriculum"),
    ("📚", "Templates"),
    ("❌", "Error Vault"),
    ("📊", "Analytics"),
    ("⚙️", "Settings"),
]

ACCENT = "#e94560"
SIDEBAR_BG = "#0d0d1a"
CONTENT_BG = "#12122a"


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # ── Init services ──────────────────────────────────────────────
        self.db = Database()
        self.cf = CFManager(handle=self.db.get_setting("cf_handle", ""))
        self.github_sync = GitHubSync(
            pat=self.db.get_setting("github_pat", ""),
            repo_name=self.db.get_setting("github_repo", ""),
        )
        self.scheduler = Scheduler(self.db)
        self.recommender = Recommender(self.db, self.cf)

        ws_path = self.db.get_setting("workspace_path", "workspace")
        self.code_runner = CodeRunner(ws_path)

        # ── Window ─────────────────────────────────────────────────────
        self.title("Titan-CP — Competitive Programming Training System")
        self.geometry("1440x860")
        self.minsize(1100, 700)
        self.configure(fg_color=CONTENT_BG)

        # ── Start background services ──────────────────────────────────
        companion_listener.start_listener(10043)

        # ── Layout ─────────────────────────────────────────────────────
        self._build_layout()
        self._bind_shortcuts()
        self._navigate(0)  # Start on dashboard
        self._poll_companion()

    # ─────────────────────────────────────────────────────────────────
    #  Layout
    # ─────────────────────────────────────────────────────────────────

    def _build_layout(self):
        # Sidebar
        self.sidebar = ctk.CTkFrame(self, fg_color=SIDEBAR_BG, width=200, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", pady=(24, 8))
        ctk.CTkLabel(logo_frame, text="⚡ TITAN-CP",
                     font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=ACCENT).pack(padx=16)
        ctk.CTkLabel(logo_frame, text="Training System",
                     font=ctk.CTkFont(size=10), text_color="#4a5568").pack()

        ctk.CTkFrame(self.sidebar, height=1, fg_color="#1e1e3e").pack(fill="x", padx=16, pady=8)

        # Nav buttons
        self._nav_btns = []
        for i, (icon, label) in enumerate(SIDEBAR_ITEMS):
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"  {icon}  {label}",
                font=ctk.CTkFont(size=13),
                anchor="w",
                fg_color="transparent",
                hover_color="#1e1e3e",
                text_color="#a0aec0",
                corner_radius=10,
                height=42,
                command=lambda idx=i: self._navigate(idx),
            )
            btn.pack(fill="x", padx=10, pady=2)
            self._nav_btns.append(btn)

        # Status bar at bottom of sidebar
        ctk.CTkFrame(self.sidebar, height=1, fg_color="#1e1e3e").pack(fill="x", padx=16, pady=8, side="bottom")
        self.lbl_companion = ctk.CTkLabel(
            self.sidebar, text="🔌 CC: Listening",
            font=ctk.CTkFont(size=11), text_color="#48bb78"
        )
        self.lbl_companion.pack(side="bottom", pady=6)

        # Content area
        self.content = ctk.CTkFrame(self, fg_color=CONTENT_BG, corner_radius=0)
        self.content.pack(side="left", fill="both", expand=True)

        # Build all tab instances once
        self._tabs = []
        self._build_tabs()

    def _build_tabs(self):
        self.tab_dashboard = DashboardTab(self.content, self.db, self.recommender)
        self.tab_solver = LiveSolverTab(
            self.content, self.db, self.cf, self.github_sync,
            self.code_runner, self.scheduler, self.recommender,
            file_watcher.code_update_queue,
        )
        self.tab_curriculum = CurriculumTab(self.content, self.db, self.recommender)
        self.tab_templates = TemplatesTab(self.content, self.db)
        self.tab_errors = ErrorVaultTab(self.content, self.db, self.scheduler)
        self.tab_analytics = AnalyticsTab(self.content, self.db)
        self.tab_settings = SettingsTab(self.content, self.db, self.github_sync, self.cf)

        self._tabs = [
            self.tab_dashboard,
            self.tab_solver,
            self.tab_curriculum,
            self.tab_templates,
            self.tab_errors,
            self.tab_analytics,
            self.tab_settings,
        ]

        self._current_tab = -1

    # ─────────────────────────────────────────────────────────────────
    #  Navigation
    # ─────────────────────────────────────────────────────────────────

    def _navigate(self, index: int):
        if index == self._current_tab:
            return
        # Hide current
        if 0 <= self._current_tab < len(self._tabs):
            self._tabs[self._current_tab].pack_forget()
            self._nav_btns[self._current_tab].configure(
                fg_color="transparent", text_color="#a0aec0")

        # Show new
        self._current_tab = index
        tab = self._tabs[index]
        tab.pack(fill="both", expand=True)
        self._nav_btns[index].configure(fg_color="#1e1e3e", text_color=ACCENT)

        # Refresh on switch
        if hasattr(tab, "refresh"):
            tab.refresh()

    # ─────────────────────────────────────────────────────────────────
    #  Keyboard shortcuts
    # ─────────────────────────────────────────────────────────────────

    def _bind_shortcuts(self):
        self.bind("<Control-n>", lambda e: self._navigate(1) or self.tab_solver._new_problem())
        self.bind("<Control-Return>", lambda e: self.tab_solver._submit_sync())
        self.bind("<Control-h>", lambda e: self.tab_solver._next_hint())
        self.bind("<Control-t>", lambda e: self._navigate(3))
        self.bind("<Control-q>", lambda e: self.tab_solver._rage_quit())
        self.bind("<Control-s>", lambda e: self.tab_settings._save())
        # Number keys 1-7 for direct tab access
        for i in range(7):
            self.bind(f"<Alt-Key-{i+1}>", lambda e, idx=i: self._navigate(idx))

    # ─────────────────────────────────────────────────────────────────
    #  Competitive Companion polling
    # ─────────────────────────────────────────────────────────────────

    def _poll_companion(self):
        try:
            while not companion_listener.incoming_queue.empty():
                raw = companion_listener.incoming_queue.get_nowait()
                parsed = companion_listener.parse_companion_data(raw)
                # Navigate to solver and load problem
                self._navigate(1)
                self.tab_solver.load_from_companion(parsed)
        except Exception:
            pass
        self.after(800, self._poll_companion)
