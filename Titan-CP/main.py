"""
Titan-CP — Entry Point
Initializes database, seeds templates, starts services, and launches the GUI.
"""

import os
import sys
import json

# Ensure the project root is on the Python path
sys.path.insert(0, os.path.dirname(__file__))

from core.database import Database


def seed_templates(db: Database):
    """Load templates from templates.json into the database (skip if already present)."""
    tmpl_path = os.path.join(os.path.dirname(__file__), "data", "templates.json")
    if not os.path.exists(tmpl_path):
        return
    try:
        with open(tmpl_path, "r", encoding="utf-8") as f:
            templates = json.load(f)
        existing = db.get_templates()
        existing_names = {t["name"] for t in existing}
        for tmpl in templates:
            if tmpl["name"] not in existing_names:
                db.add_template(
                    name=tmpl["name"],
                    tags=tmpl["tags"],
                    code=tmpl["code"],
                    language=tmpl.get("language", "cpp"),
                )
        print(f"[Main] Seeded {len(templates)} templates.")
    except Exception as e:
        print(f"[Main] Template seeding failed: {e}")


def main():
    # Init DB first
    db = Database()
    seed_templates(db)

    # Create workspace directory
    ws_path = db.get_setting("workspace_path", "workspace")
    os.makedirs(ws_path, exist_ok=True)

    # Launch GUI (import after DB is ready)
    from ui.app import App
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
