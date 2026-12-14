"""The core of Saathi. No Telegram code here, so everything can be tested without a phone."""
import json
import re
from datetime import timedelta
from pathlib import Path

from .db import Database, iso, parse, utcnow
from .i18n import CHOOSE_LANGUAGE, NO, T, YES
from .llm import LLMError
from .prompts import build_classroom_system, build_system, build_task_system, SUMMARY_RULES
from .safety import check_risk, safety_reply

MISSIONS = json.loads((Path(__file__).resolve().parent.parent / "data" / "missions.json").read_text(encoding="utf-8"))
MAX_REPLY = 3500


class Saathi:
    def __init__(self, db: Database, llm, settings, clock=utcnow):
        self.db, self.llm, self.s, self.clock = db, llm, settings, clock

    # ------------------------------------------------------------------ helpers
    def _now(self):
        return iso(self.clock())

    def get_student(self, uid):
        return self.db.one("SELECT * FROM students WHERE id=?", (uid,))

    def _lang(self, st):
        return "hi" if st is not None and st["language"] == "hi" else "en"

    def _t(self, st, key, **kw):
        return T[self._lang(st)][key].format(**kw)

    def _event(self, uid, kind, meta=""):
        self.db.execute("INSERT INTO events(student_id,kind,meta,ts) VALUES(?,?,?,?)", (uid, kind, meta, self._now()))

    def _save_msg(self, uid, role, content):
        self.db.execute("INSERT INTO messages(student_id,role,content,ts) VALUES(?,?,?,?)", (uid, role, content, self._now()))

    def _history(self, uid):
        rows = self.db.all("SELECT role,content FROM messages WHERE student_id=? ORDER BY id DESC LIMIT ?",
                           (uid, self.s.history_turns * 2))
        rows = list(reversed(rows))
        while rows and rows[0]["role"] != "user":   # the AI needs the history to start with the student
            rows.pop(0)
        return [(r["role"], r["content"]) for r in rows]

    def _goals(self, uid, active_only=True):
        q = "SELECT * FROM goals WHERE student_id=?" + (" AND status='active'" if active_only else "") + " ORDER BY id"
        return self.db.all(q, (uid,))

    def _open_tasks(self, uid):
        return self.db.all("SELECT * FROM tasks WHERE student_id=? AND status='open' ORDER BY id", (uid,))

    @staticmethod
    def _clip(text):
        return text if len(text) <= MAX_REPLY else text[:MAX_REPLY].rsplit(" ", 1)[0] + "..."

    # ------------------------------------------------------------------ entry points
    def start(self, uid):
        st = self.get_student(uid)
        if st is not None and st["state"] == "ready":
            return [self._t(st, "welcome_back", name=st["name"])]
        if st is None:
            self.db.execute("INSERT INTO students(id,state,created_at,last_active) VALUES(?,?,?,?)",
                            (uid, "language", self._now(), self._now()))
        else:
            self.db.execute("UPDATE students SET state='language' WHERE id=?", (uid,))
        return [CHOOSE_LANGUAGE]

    def handle_text(self, uid, text):
        st = self.get_student(uid)
        if st is None:
            return self.start(uid)
        text = (text or "").strip()
        if not text:
            return []
        if st["state"] == "language_change":
            return self.change_language(st, text)
        if st["state"] != "ready":
            return self._onboard(st, text)
        return self._chat(st, text)

    def handle_command(self, uid, cmd, args=""):
        cmd = cmd.lower().lstrip("/")
        args = (args or "").strip()
        if cmd == "start":
            return self.start(uid)
        if cmd == "teacher":
            return self.teacher_report(uid)
        st = self.get_student(uid)
        if st is None or st["state"] != "ready":
            return [T["en"]["start_first"] + " / " + T["hi"]["start_first"]]
        self.db.execute("UPDATE students SET last_active=? WHERE id=?", (self._now(), uid))
        handlers = {
            "help": lambda: [self._t(st, "help")],
            "goal": lambda: self.set_goal(st, args),
            "goals": lambda: self.list_goals(st),
            "task": lambda: self.new_task(st),
            "tasks": lambda: self.list_tasks(st),
            "done": lambda: self.finish_task(st, args),
            "checkin": lambda: self.checkin(st, args),
            "mission": lambda: self.mission(st, args),
            "language": lambda: self.ask_language(st),
            "privacy": lambda: [self._t(st, "privacy")],
            "delete": lambda: self.delete_data(uid),
        }
        fn = handlers.get(cmd)
        return fn() if fn else [self._t(st, "unknown")]

    # ------------------------------------------------------------------ onboarding
    def _onboard(self, st, text):
        uid, state, low = st["id"], st["state"], text.lower()
        if state == "language":
            lang = "en" if low in ("1", "english", "en") else "hi" if low in ("2", "hindi", "hi", "हिंदी", "हिन्दी") else None
            if lang is None:
                return [CHOOSE_LANGUAGE]
            self.db.execute("UPDATE students SET language=?, state='consent' WHERE id=?", (lang, uid))
            return [T[lang]["consent"]]
        if state == "consent":
            if low in YES or low.startswith(("yes", "haan", "हाँ", "हां")):
                self.db.execute("UPDATE students SET consent=1, state='name' WHERE id=?", (uid,))
                return [self._t(st, "ask_name")]
            if low in NO or low.startswith(("no", "nahi", "नहीं")):
                msg = self._t(st, "consent_no")
                self.db.execute("DELETE FROM students WHERE id=?", (uid,))
                return [msg]
            return [self._t(st, "consent_retry")]
        if state == "name":
            name = re.sub(r"\s+", " ", text)[:40]
            self.db.execute("UPDATE students SET name=?, state='class' WHERE id=?", (name, uid))
            return [T[self._lang(st)]["ask_class"].format(name=name)]
        if state == "class":
            m = re.search(r"\b(1[0-2]|[1-9])\b", text)
            if not m:
                return [self._t(st, "bad_class")]
            self.db.execute("UPDATE students SET class_level=?, state='ready' WHERE id=?", (m.group(1), uid))
            self._event(uid, "onboarded")
            fresh = self.get_student(uid)
            return [self._t(fresh, "welcome", name=fresh["name"])]
        return []

    # ------------------------------------------------------------------ chat with memory
    def _chat(self, st, text):
        uid = st["id"]
        self.db.execute("UPDATE students SET last_active=? WHERE id=?", (self._now(), uid))
        self._event(uid, "message")
        risk = check_risk(text)
        if risk:                       # safety first; the message text is NOT stored
            self._event(uid, "safety_flag", risk)
            return [safety_reply(self._lang(st))]
        system = build_system(st, self._goals(uid), self._open_tasks(uid))
        history = self._history(uid)
        try:
            reply = self.llm.generate(system, history, text)
        except LLMError as e:
            print("AI error:", e)
            self._event(uid, "llm_error")
            return [self._t(st, "ai_error")]
        reply = self._clip(reply)
        self._save_msg(uid, "user", text)
        self._save_msg(uid, "assistant", reply)
        self._maybe_summarize(uid)
        return [reply]

    def _maybe_summarize(self, uid):
        self.db.execute("UPDATE students SET msgs_since_summary=msgs_since_summary+1 WHERE id=?", (uid,))
        st = self.get_student(uid)
        if st["msgs_since_summary"] < self.s.summary_every:
            return
        recent = self.db.all("SELECT role,content FROM messages WHERE student_id=? ORDER BY id DESC LIMIT ?",
                             (uid, self.s.summary_every * 2))
        convo = "\n".join(f"{r['role']}: {r['content']}" for r in reversed(recent))
        prompt = f"Previous summary: {st['summary'] or 'none'}\n\nRecent conversation:\n{convo}"
        try:
            summary = self.llm.generate(SUMMARY_RULES, [], prompt)
        except LLMError as e:
            print("Summary error:", e)
            return
        self.db.execute("UPDATE students SET summary=?, msgs_since_summary=0 WHERE id=?", (summary[:600], uid))
        self._event(uid, "summary_updated")

    # ------------------------------------------------------------------ goals and tasks
    def set_goal(self, st, text):
        if not text:
            return [self._t(st, "goal_usage")]
        if check_risk(text):
            return [safety_reply(self._lang(st))]
        self.db.execute("INSERT INTO goals(student_id,text,created_at) VALUES(?,?,?)", (st["id"], text[:200], self._now()))
        self._event(st["id"], "goal_set")
        return [self._t(st, "goal_saved", goal=text[:200])]

    def list_goals(self, st):
        goals = self._goals(st["id"])
        if not goals:
            return [self._t(st, "no_goals")]
        return [self._t(st, "goals_head", items="\n".join(f"{i}. {g['text']}" for i, g in enumerate(goals, 1)))]

    def new_task(self, st):
        uid = st["id"]
        goals = self._goals(uid)
        if not goals:
            return [self._t(st, "need_goal")]
        goal = goals[-1]
        done = [r["text"] for r in self.db.all(
            "SELECT text FROM tasks WHERE student_id=? AND status='done' ORDER BY id DESC LIMIT 3", (uid,))]
        system = build_task_system(st, goal["text"], done)
        try:
            raw = self.llm.generate(system, [], f"Give one small task for the goal: {goal['text']}")
        except LLMError as e:
            print("AI error:", e)
            self._event(uid, "llm_error")
            return [self._t(st, "ai_error")]
        task = next((ln.strip(" \"'*-") for ln in raw.splitlines() if ln.strip()), raw)[:300]
        self.db.execute("INSERT INTO tasks(student_id,goal_id,text,source,created_at) VALUES(?,?,?,?,?)",
                        (uid, goal["id"], task, "ai", self._now()))
        self._event(uid, "task_given")
        return [self._t(st, "task_new", task=task)]

    def list_tasks(self, st):
        tasks = self._open_tasks(st["id"])
        if not tasks:
            return [self._t(st, "tasks_none")]
        return [self._t(st, "tasks_head", items="\n".join(f"{i}. {t['text']}" for i, t in enumerate(tasks, 1)))]

    def finish_task(self, st, note):
        uid = st["id"]
        tasks = self._open_tasks(uid)
        if not tasks:
            return [self._t(st, "done_none")]
        task = tasks[0]
        self.db.execute("UPDATE tasks SET status='done', note=?, done_at=? WHERE id=?", (note[:300], self._now(), task["id"]))
        self._event(uid, "task_done")
        return [self._t(st, "done_ok", name=st["name"], task=task["text"])]

    # ------------------------------------------------------------------ check-in
    def checkin(self, st, args, score=None):
        if score is None and not args:
            return [self._t(st, "checkin_prompt")]
        if score is None:
            m = re.fullmatch(r"[1-5]", args.strip())
            if not m:
                return [self._t(st, "checkin_usage")]
            score = int(args.strip())
        uid = st["id"]
        self.db.execute("INSERT INTO checkins(student_id,score,ts) VALUES(?,?,?)", (uid, score, self._now()))
        self._event(uid, "checkin", str(score))
        first = self.db.one("SELECT score FROM checkins WHERE student_id=? ORDER BY id LIMIT 1", (uid,))["score"]
        n = self.db.one("SELECT COUNT(*) c FROM checkins WHERE student_id=?", (uid,))["c"]
        change = self._t(st, "checkin_change", first=first) if n > 1 else ""
        return [self._t(st, "checkin_saved", score=score, change=change)]

    def save_checkin_button(self, uid, score):
        st = self.get_student(uid)
        if st is None or st["state"] != "ready" or score not in (1, 2, 3, 4, 5):
            return []
        return self.checkin(st, "", score=score)

    # ------------------------------------------------------------------ missions
    def mission(self, st, arg):
        lang = self._lang(st)
        key = arg.lower().strip()
        if key not in MISSIONS:
            titles = {k: v["title"][lang] for k, v in MISSIONS.items()}
            return [self._t(st, "mission_list", **titles)]
        m = MISSIONS[key]
        self.db.execute("INSERT INTO tasks(student_id,goal_id,text,source,created_at) VALUES(?,?,?,?,?)",
                        (st["id"], None, m["title"][lang], f"mission:{key}", self._now()))
        self._event(st["id"], "mission_started", key)
        return [self._t(st, "mission_start", title=m["title"][lang], steps=m["steps"][lang])]

    # ------------------------------------------------------------------ language, privacy, delete
    def ask_language(self, st):
        self.db.execute("UPDATE students SET state='language_change' WHERE id=?", (st["id"],))
        return [self._t(st, "language_ask")]

    def change_language(self, st, text):
        low = text.lower().strip()
        lang = "en" if low in ("1", "english", "en") else "hi" if low in ("2", "hindi", "hi", "हिंदी", "हिन्दी") else None
        if lang is None:
            return [self._t(st, "language_ask")]
        self.db.execute("UPDATE students SET language=?, state='ready' WHERE id=?", (lang, st["id"]))
        return [T[lang]["language_set"]]

    def delete_data(self, uid):
        st = self.get_student(uid)
        msg = self._t(st, "deleted")
        for table, col in (("messages", "student_id"), ("goals", "student_id"), ("tasks", "student_id"),
                           ("checkins", "student_id"), ("events", "student_id"), ("students", "id")):
            self.db.execute(f"DELETE FROM {table} WHERE {col}=?", (uid,))
        return [msg]

    # ------------------------------------------------------------------ follow-ups (run by a scheduler)
    def due_followups(self, now=None):
        now = now or self.clock()
        cutoff = now - timedelta(hours=self.s.followup_hours)
        out = []
        for st in self.db.all("SELECT * FROM students WHERE state='ready' AND consent=1"):
            last = parse(st["last_followup_at"])
            if last and last > cutoff:
                continue
            task = self.db.one("SELECT * FROM tasks WHERE student_id=? AND status='open' AND created_at<=? ORDER BY id LIMIT 1",
                               (st["id"], iso(cutoff)))
            if task:
                out.append((st["id"], self._t(st, "followup_task", name=st["name"], task=task["text"]), "task"))
                continue
            created = parse(st["created_at"])
            if created and created > cutoff:
                continue
            lastci = self.db.one("SELECT ts FROM checkins WHERE student_id=? ORDER BY id DESC LIMIT 1", (st["id"],))
            if lastci is None or parse(lastci["ts"]) < now - timedelta(days=7):
                out.append((st["id"], self._t(st, "followup_checkin", name=st["name"]), "checkin"))
        for uid, _, _ in out:
            self.db.execute("UPDATE students SET last_followup_at=? WHERE id=?", (iso(now), uid))
            self._event(uid, "followup_sent")
        return out

    # ------------------------------------------------------------------ teacher view
    def metrics(self):
        q = lambda sql, p=(): self.db.one(sql, p)[0]
        given = q("SELECT COUNT(*) FROM tasks")
        done = q("SELECT COUNT(*) FROM tasks WHERE status='done'")
        rows, paired = [], []
        for st in self.db.all("SELECT * FROM students WHERE state='ready' AND consent=1 ORDER BY name"):
            cis = [r["score"] for r in self.db.all("SELECT score FROM checkins WHERE student_id=? ORDER BY id", (st["id"],))]
            goals = [g["text"] for g in self._goals(st["id"])]
            if len(cis) >= 2:
                paired.append((cis[0], cis[-1]))
            rows.append({
                "name": st["name"], "class": st["class_level"], "language": st["language"],
                "goal": goals[-1] if goals else "",
                "tasks_open": q("SELECT COUNT(*) FROM tasks WHERE student_id=? AND status='open'", (st["id"],)),
                "tasks_done": q("SELECT COUNT(*) FROM tasks WHERE student_id=? AND status='done'", (st["id"],)),
                "first_checkin": cis[0] if cis else None, "last_checkin": cis[-1] if cis else None,
            })
        return {
            "students": len(rows), "messages": q("SELECT COUNT(*) FROM events WHERE kind='message'"),
            "tasks_given": given, "tasks_done": done,
            "completion_pct": round(100 * done / given) if given else 0,
            "avg_first_checkin": round(sum(a for a, _ in paired) / len(paired), 2) if paired else None,
            "avg_latest_checkin": round(sum(b for _, b in paired) / len(paired), 2) if paired else None,
            "safety_flags": q("SELECT COUNT(*) FROM events WHERE kind='safety_flag'"),
            "rows": rows,
        }

    def teacher_report(self, uid):
        if uid not in self.s.teacher_ids:
            st = self.get_student(uid)
            return [self._t(st, "not_teacher")]
        m = self.metrics()
        lines = [f"Students: {m['students']} | Messages: {m['messages']}",
                 f"Tasks: {m['tasks_done']} done of {m['tasks_given']} given ({m['completion_pct']}%)"]
        if m["avg_first_checkin"] is not None:
            lines.append(f"Confidence (1-5): first {m['avg_first_checkin']} -> latest {m['avg_latest_checkin']}")
        lines.append(f"Safety flags: {m['safety_flags']} (message text is not stored)")
        for r in m["rows"][:30]:
            lines.append(f"- {r['name']} (Class {r['class']}): goal: {r['goal'] or '-'}; tasks {r['tasks_done']} done, {r['tasks_open']} open")
        return ["\n".join(lines)]

    # ------------------------------------------------------------------ smartboard (no student memory)
    def classroom_answer(self, question, class_level="", language="en"):
        question = (question or "").strip()
        if not question:
            return ""
        if check_risk(question):
            return safety_reply(language)
        try:
            return self._clip(self.llm.generate(build_classroom_system(class_level, language), [], question))
        except LLMError as e:
            print("AI error:", e)
            return T["hi" if language == "hi" else "en"]["ai_error"]
