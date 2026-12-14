"""Teacher report: writes teacher_report.html and teacher_report.csv from the database.
Run with:  python report.py"""
import csv
import html

from saathi.brain import Saathi
from saathi.config import load_settings
from saathi.db import Database
from saathi.llm import MockLLM

settings = load_settings()
brain = Saathi(Database(settings.db_path), MockLLM(), settings)
m = brain.metrics()

with open("teacher_report.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["name", "class", "language", "goal", "tasks_done", "tasks_open", "first_checkin", "last_checkin"])
    for r in m["rows"]:
        w.writerow([r["name"], r["class"], r["language"], r["goal"], r["tasks_done"], r["tasks_open"],
                    r["first_checkin"], r["last_checkin"]])

cards = [("Students", m["students"]), ("Messages", m["messages"]),
         ("Tasks done / given", f"{m['tasks_done']} / {m['tasks_given']} ({m['completion_pct']}%)"),
         ("Confidence first to latest (1-5)",
          f"{m['avg_first_checkin']} to {m['avg_latest_checkin']}" if m["avg_first_checkin"] is not None else "not enough check-ins yet"),
         ("Safety flags", m["safety_flags"])]
rows = "".join(
    "<tr>" + "".join(f"<td>{html.escape(str(v if v is not None else '-'))}</td>" for v in
                     (r["name"], r["class"], r["goal"], r["tasks_done"], r["tasks_open"], r["first_checkin"], r["last_checkin"])) + "</tr>"
    for r in m["rows"])
page = f"""<!doctype html><meta charset="utf-8"><title>Saathi teacher report</title>
<style>body{{font-family:system-ui;margin:24px;color:#1f2a5c}}.c{{display:inline-block;background:#eef3f8;border-radius:12px;padding:14px 18px;margin:6px}}
.c b{{display:block;font-size:26px}}table{{border-collapse:collapse;margin-top:18px}}td,th{{border:1px solid #c9d1e0;padding:8px 12px}}th{{background:#1f2a5c;color:#fff}}</style>
<h1>Saathi: teacher report</h1>{"".join(f'<div class=c><b>{html.escape(str(v))}</b>{k}</div>' for k, v in cards)}
<table><tr><th>Name</th><th>Class</th><th>Goal</th><th>Tasks done</th><th>Tasks open</th><th>First check-in</th><th>Latest check-in</th></tr>{rows}</table>
<p>Only students who gave consent are shown. Safety-flagged message text is never stored.</p>"""
open("teacher_report.html", "w", encoding="utf-8").write(page)
print("Wrote teacher_report.html and teacher_report.csv")
