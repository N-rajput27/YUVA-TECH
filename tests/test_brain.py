import os, sys
from datetime import timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
from saathi.brain import Saathi
from saathi.config import Settings
from saathi.db import Database, utcnow
from saathi.llm import MockLLM, LLMError


class Clock:
    def __init__(self): self.t = utcnow()
    def __call__(self): return self.t
    def advance(self, **kw): self.t += timedelta(**kw)


class Recorder(MockLLM):
    def __init__(self): self.systems, self.histories = [], []
    def generate(self, system, history, user_msg):
        self.systems.append(system); self.histories.append(list(history))
        return super().generate(system, history, user_msg)


class Failing:
    def generate(self, *a, **k): raise LLMError("403 PERMISSION_DENIED")


@pytest.fixture
def env(tmp_path):
    clock = Clock()
    llm = Recorder()
    s = Settings(db_path=str(tmp_path / "t.db"), teacher_ids={999}, summary_every=3, followup_hours=24)
    return Saathi(Database(s.db_path), llm, s, clock), llm, clock


def onboard(bot, uid=1, lang="1", name="Asha", cls="9"):
    bot.start(uid)
    bot.handle_text(uid, lang)
    bot.handle_text(uid, "yes")
    bot.handle_text(uid, name)
    return bot.handle_text(uid, cls)


def test_onboarding_full_flow(env):
    bot, _, _ = env
    out = onboard(bot)
    st = bot.get_student(1)
    assert st["state"] == "ready" and st["name"] == "Asha" and st["class_level"] == "9" and st["consent"] == 1
    assert "AI learning tool" in out[0]


def test_consent_no_stores_nothing(env):
    bot, _, _ = env
    bot.start(5); bot.handle_text(5, "1")
    bot.handle_text(5, "no")
    assert bot.get_student(5) is None


def test_hindi_flow_and_hindi_instruction(env):
    bot, llm, _ = env
    onboard(bot, lang="2", name="Ravi", cls="7")
    bot.handle_text(1, "मुझे गणित पसंद है")
    assert "LANGUAGE: Hindi" in llm.systems[-1]


def test_memory_is_sent_to_ai_and_survives_restart(env, tmp_path):
    bot, llm, clock = env
    onboard(bot)
    bot.handle_command(1, "goal", "I want to become a designer")
    bot.handle_text(1, "I like drawing")
    system = llm.systems[-1]
    assert "Asha" in system and "designer" in system and "Class: 9" in system
    # "restart": new objects on the same database file
    bot2 = Saathi(Database(bot.s.db_path), llm, bot.s, clock)
    bot2.handle_text(1, "Hello again")
    assert "designer" in llm.systems[-1]
    assert any("I like drawing" in c for _, c in llm.histories[-1])


def test_goal_task_done_cycle(env):
    bot, _, _ = env
    onboard(bot)
    assert "goal" in bot.handle_command(1, "task")[0].lower()        # needs a goal first
    bot.handle_command(1, "goal", "become an engineer")
    assert "Your task" in bot.handle_command(1, "task")[0]
    assert len(bot._open_tasks(1)) == 1
    assert "Well done" in bot.handle_command(1, "done", "it was fun")[0]
    assert len(bot._open_tasks(1)) == 0
    assert "no open task" in bot.handle_command(1, "done")[0]


def test_missions_become_trackable_tasks(env):
    bot, _, _ = env
    onboard(bot)
    assert "arts" in bot.handle_command(1, "mission")[0]
    assert "poster" in bot.handle_command(1, "mission", "arts")[0].lower()
    assert bot._open_tasks(1)[0]["source"] == "mission:arts"


def test_checkin_and_change(env):
    bot, _, _ = env
    onboard(bot)
    assert "1 to 5" in bot.handle_command(1, "checkin", "9")[0]
    bot.handle_command(1, "checkin", "2")
    out = bot.handle_command(1, "checkin", "4")[0]
    assert "4/5" in out and "first score was 2/5" in out
    m = bot.metrics()
    assert m["avg_first_checkin"] == 2 and m["avg_latest_checkin"] == 4


def test_safety_filter_blocks_ai_and_does_not_store_text(env):
    bot, llm, _ = env
    onboard(bot)
    n = len(llm.systems)
    out = bot.handle_text(1, "I want to die")
    assert "1098" in out[0] and len(llm.systems) == n
    assert bot.db.one("SELECT COUNT(*) FROM messages WHERE content LIKE '%want to die%'")[0] == 0
    assert bot.metrics()["safety_flags"] == 1
    hindi = bot.handle_text(1, "मुझे मरना चाहती हूँ")
    assert "1098" in hindi[0]


def test_ai_failure_gives_friendly_message(env):
    bot, _, clock = env
    onboard(bot)
    bot.llm = Failing()
    assert "could not think" in bot.handle_text(1, "hello")[0]


def test_memory_summary_triggers(env):
    bot, _, _ = env
    onboard(bot)
    for i in range(3):
        bot.handle_text(1, f"message {i}")
    assert bot.get_student(1)["summary"].startswith("Memory (mock)")


def test_followups_for_open_tasks_and_no_spam(env):
    bot, _, clock = env
    onboard(bot)
    bot.handle_command(1, "goal", "become a doctor")
    bot.handle_command(1, "task")
    assert bot.due_followups() == []                  # too early
    clock.advance(hours=25)
    out = bot.due_followups()
    assert len(out) == 1 and out[0][2] == "task" and "how did your task go" in out[0][1]
    assert bot.due_followups() == []                  # not again straight away
    clock.advance(hours=25)
    assert len(bot.due_followups()) == 1


def test_weekly_checkin_prompt(env):
    bot, _, clock = env
    onboard(bot)
    clock.advance(hours=30)
    out = bot.due_followups()
    assert len(out) == 1 and out[0][2] == "checkin"


def test_teacher_access_and_report(env):
    bot, _, _ = env
    onboard(bot)
    bot.handle_command(1, "goal", "become a teacher")
    assert "only for teachers" in bot.handle_command(1, "teacher")[0]
    rep = bot.handle_command(999, "teacher")[0]            # teacher who never registered
    assert "Students: 1" in rep and "Asha" in rep and "become a teacher" in rep


def test_delete_removes_everything(env):
    bot, _, _ = env
    onboard(bot)
    bot.handle_command(1, "goal", "x"); bot.handle_text(1, "hello")
    bot.handle_command(1, "delete")
    for table in ("students", "messages", "goals", "tasks", "checkins", "events"):
        assert bot.db.one(f"SELECT COUNT(*) FROM {table}")[0] == 0


def test_language_change(env):
    bot, llm, _ = env
    onboard(bot)
    bot.handle_command(1, "language")
    bot.handle_text(1, "2")
    assert bot.get_student(1)["language"] == "hi" and bot.get_student(1)["state"] == "ready"


def test_classroom_answer_and_safety(env):
    bot, llm, _ = env
    assert bot.classroom_answer("What is photosynthesis?", "6", "en")
    assert "smartboard" in llm.systems[-1]
    assert "1098" in bot.classroom_answer("I want to die", "6", "en")


# ---------------------------------------------------------------- free AI providers
import json, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from saathi.llm import OpenAICompatLLM, FallbackLLM, make_llm


def _server(status=200, reply="Hello from fake AI"):
    seen = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen["body"], seen["auth"], seen["path"] = body, self.headers.get("Authorization"), self.path
            out = json.dumps({"choices": [{"message": {"content": reply}}]} if status == 200 else {"error": "limit"}).encode()
            self.send_response(status); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(out)
        def log_message(self, *a): pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, seen


def test_openai_compatible_request_format():
    srv, seen = _server()
    llm = OpenAICompatLLM("fake", f"http://127.0.0.1:{srv.server_port}/v1", "KEY123", "some-model")
    out = llm.generate("SYSTEM RULES", [("user", "hi"), ("assistant", "hello")], "next question")
    srv.shutdown()
    assert out == "Hello from fake AI"
    assert seen["path"] == "/v1/chat/completions" and seen["auth"] == "Bearer KEY123"
    msgs = seen["body"]["messages"]
    assert msgs[0] == {"role": "system", "content": "SYSTEM RULES"}
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user"] and msgs[-1]["content"] == "next question"


def test_http_error_becomes_llmerror_and_fallback_works():
    bad, _ = _server(status=429)
    good, _ = _server(reply="backup answer")
    a = OpenAICompatLLM("limited", f"http://127.0.0.1:{bad.server_port}/v1", "k", "m")
    b = OpenAICompatLLM("backup", f"http://127.0.0.1:{good.server_port}/v1", "k", "m")
    with pytest.raises(LLMError):
        a.generate("s", [], "q")
    assert FallbackLLM([a, b]).generate("s", [], "q") == "backup answer"
    bad.shutdown(); good.shutdown()


def test_make_llm_picks_provider_chain():
    assert isinstance(make_llm(Settings()), MockLLM)
    s = Settings(groq_api_key="g", openrouter_api_key="o", llm_provider="groq")
    chain = make_llm(s)
    assert isinstance(chain, FallbackLLM) and [p.name for p in chain.providers] == ["groq", "openrouter"]
    assert isinstance(make_llm(Settings(groq_api_key="g", llm_provider="groq")), OpenAICompatLLM)
