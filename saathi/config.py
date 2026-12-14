import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


def _ids(value: str) -> set:
    return {int(x) for x in value.replace(" ", "").split(",") if x.strip().isdigit()}


@dataclass
class Settings:
    telegram_token: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    llm_provider: str = "groq"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    openrouter_api_key: str = ""
    openrouter_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    db_path: str = "saathi.db"
    teacher_ids: set = field(default_factory=set)
    followup_hours: int = 24
    summary_every: int = 12      # compress memory after this many messages
    history_turns: int = 8       # recent turns sent to the AI each time


def load_settings() -> Settings:
    g = lambda k, d="": os.getenv(k, d).strip()
    keys = {"groq": g("GROQ_API_KEY"), "openrouter": g("OPENROUTER_API_KEY"), "gemini": g("GEMINI_API_KEY")}
    first_with_key = next((k for k in ("groq", "openrouter", "gemini") if keys[k]), "mock")
    return Settings(
        telegram_token=g("TELEGRAM_BOT_TOKEN"),
        gemini_api_key=keys["gemini"], gemini_model=g("GEMINI_MODEL", "gemini-2.5-flash"),
        groq_api_key=keys["groq"], groq_model=g("GROQ_MODEL", "llama-3.3-70b-versatile"),
        openrouter_api_key=keys["openrouter"],
        openrouter_model=g("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free"),
        llm_provider=g("LLM_PROVIDER").lower() or first_with_key,
        db_path=g("DB_PATH", "saathi.db"),
        teacher_ids=_ids(g("TEACHER_IDS")),
        followup_hours=int(g("FOLLOWUP_HOURS", "24") or 24),
    )
