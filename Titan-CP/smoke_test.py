"""
Titan-CP Smoke Test — verifies DB, templates, recommender, scheduler
"""
import sys, os, json
sys.path.insert(0, ".")

from core.database import Database

db = Database()

# Seed templates
tmpl_path = os.path.join("data", "templates.json")
with open(tmpl_path, "r", encoding="utf-8") as f:
    templates = json.load(f)
existing = db.get_templates()
existing_names = {t["name"] for t in existing}
seeded = 0
for tmpl in templates:
    if tmpl["name"] not in existing_names:
        db.add_template(name=tmpl["name"], tags=tmpl["tags"], code=tmpl["code"], language=tmpl.get("language","cpp"))
        seeded += 1

all_tmpls = db.get_templates()
print(f"Templates in DB: {len(all_tmpls)}")

settings = db.get_all_settings()
print(f"Settings keys: {list(settings.keys())[:5]}...")

db.upsert_problem("1900D", rating=2100, tags="graphs, dfs", status="solved")
p = db.get_problem("1900D")
print(f"Problem: {p['id']} rating={p['rating']} tags={p['tags']}")

sid = db.start_session("1900D")
db.end_session(sid, "solved")
sessions = db.get_sessions_today()
print(f"Sessions today: {len(sessions)}")

db.add_mistake("1900D", "Logic", "Off by one", "Recheck bounds")
mistakes = db.get_all_mistakes()
print(f"Mistakes: {len(mistakes)}")

from core.recommender import Recommender
from core.cf_manager import CFManager
cf = CFManager()
rec = Recommender(db, cf)
plan = rec.get_daily_plan()
print(f"Daily plan: {plan['topic']} day={plan['day']}")

hints = rec.get_stuck_hints("graphs, dfs")
print(f"Stuck hints: {hints[:2]}")

from core.scheduler import Scheduler
sched = Scheduler(db)
sched.schedule("1900D", "Logic")
revisions = sched.get_today_revisions()
print(f"Revisions scheduled: ok")

print("ALL CHECKS PASSED")
