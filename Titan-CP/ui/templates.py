"""
Titan-CP — Template Library Tab
Searchable C++ snippet library with tags and copy-to-clipboard.
"""

import customtkinter as ctk
import tkinter as tk

try:
    import pyperclip
    CLIP_OK = True
except ImportError:
    CLIP_OK = False


class TemplatesTab(ctk.CTkFrame):
    def __init__(self, parent, db, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self._current_templates = []
        self._build()
        self.refresh()

    def _build(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=16)
        hdr.pack(fill="x", padx=20, pady=(20, 8))
        ctk.CTkLabel(hdr, text="📚 Template Library",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color="#e94560").pack(side="left", padx=20, pady=14)

        # Search
        self.entry_search = ctk.CTkEntry(hdr, placeholder_text="Search templates / tags…",
                                          width=260, font=ctk.CTkFont(size=14))
        self.entry_search.pack(side="left", padx=8)
        self.entry_search.bind("<KeyRelease>", lambda e: self.refresh())
        ctk.CTkButton(hdr, text="🔍 Search", command=self.refresh,
                      fg_color="#2d2d4e", hover_color="#3d3d6e", width=90).pack(side="left")

        # Body: left list + right detail
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        body.columnconfigure(0, weight=2)
        body.columnconfigure(1, weight=5)

        # Left: template cards
        self.list_frame = ctk.CTkScrollableFrame(body, fg_color="#1a1a2e", corner_radius=14)
        self.list_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        # Right: code viewer
        right = ctk.CTkFrame(body, fg_color="#1a1a2e", corner_radius=14)
        right.grid(row=0, column=1, sticky="nsew")

        rh = ctk.CTkFrame(right, fg_color="transparent")
        rh.pack(fill="x", padx=12, pady=(12, 0))
        self.lbl_tmpl_name = ctk.CTkLabel(rh, text="Select a template",
                                           font=ctk.CTkFont(size=16, weight="bold"),
                                           text_color="#e2e8f0")
        self.lbl_tmpl_name.pack(side="left")
        ctk.CTkButton(rh, text="📋 Copy", command=self._copy_code,
                      fg_color="#2b6cb0", hover_color="#1a4a8a", width=80).pack(side="right")

        self.lbl_tags = ctk.CTkLabel(right, text="",
                                      font=ctk.CTkFont(size=11), text_color="#718096")
        self.lbl_tags.pack(anchor="w", padx=14, pady=(2, 4))

        self.txt_code = ctk.CTkTextbox(right, fg_color="#0d1117",
                                        text_color="#c9d1d9",
                                        font=ctk.CTkFont(family="Consolas", size=13),
                                        corner_radius=10, wrap="none")
        self.txt_code.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.lbl_copy_status = ctk.CTkLabel(right, text="",
                                             font=ctk.CTkFont(size=12), text_color="#48bb78")
        self.lbl_copy_status.pack(pady=(0, 8))

    def refresh(self, tags: str = ""):
        search = self.entry_search.get().strip()
        self._current_templates = self.db.get_templates(search=search)
        # Clear list
        for w in self.list_frame.winfo_children():
            w.destroy()
        if not self._current_templates:
            ctk.CTkLabel(self.list_frame, text="No templates found.",
                         font=ctk.CTkFont(size=13), text_color="#718096").pack(pady=20)
            return
        for tmpl in self._current_templates:
            self._make_card(tmpl)

    def _make_card(self, tmpl: dict):
        card = ctk.CTkFrame(self.list_frame, fg_color="#0f0f23", corner_radius=10,
                            cursor="hand2")
        card.pack(fill="x", padx=8, pady=4)
        ctk.CTkLabel(card, text=tmpl["name"],
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#e2e8f0").pack(anchor="w", padx=12, pady=(8, 0))
        tag_text = "  ".join(f"#{t.strip()}" for t in tmpl["tags"].split(",") if t.strip())
        ctk.CTkLabel(card, text=tag_text,
                     font=ctk.CTkFont(size=11), text_color="#e94560").pack(
            anchor="w", padx=12, pady=(0, 8))
        card.bind("<Button-1>", lambda e, t=tmpl: self._select(t))
        for child in card.winfo_children():
            child.bind("<Button-1>", lambda e, t=tmpl: self._select(t))

    def _select(self, tmpl: dict):
        self.lbl_tmpl_name.configure(text=tmpl["name"])
        self.lbl_tags.configure(text="  ".join(f"#{t.strip()}" for t in tmpl["tags"].split(",") if t.strip()))
        self.txt_code.configure(state="normal")
        self.txt_code.delete("1.0", "end")
        self.txt_code.insert("end", tmpl["code"])
        self.lbl_copy_status.configure(text="")

    def _copy_code(self):
        code = self.txt_code.get("1.0", "end").strip()
        if not code:
            return
        if CLIP_OK:
            pyperclip.copy(code)
            self.lbl_copy_status.configure(text="✅ Copied to clipboard!")
        else:
            self.lbl_copy_status.configure(text="⚠️ pyperclip not available.")
        self.after(2000, lambda: self.lbl_copy_status.configure(text=""))

    def suggest_for_tags(self, tags: str):
        """Called by Live Solver to highlight relevant templates."""
        self.entry_search.delete(0, "end")
        self.entry_search.insert(0, tags.split(",")[0].strip() if tags else "")
        self.refresh()
