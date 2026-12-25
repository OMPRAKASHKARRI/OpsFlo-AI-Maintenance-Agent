"""Environment settings. Secrets come only from the environment or .env."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_MODEL = "openai/gpt-oss-120b"


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = ""
    groq_model: str = DEFAULT_MODEL
    database_url: str = "sqlite:///./opsflo.db"
    log_level: str = "INFO"
    audit_log_path: str = "logs/audit.jsonl"
    groq_timeout: float = 20.0
    groq_max_retries: int = 2

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        return cls(
            groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
            groq_model=os.getenv("GROQ_MODEL", "").strip() or DEFAULT_MODEL,
            database_url=os.getenv("DATABASE_URL", "").strip() or cls.database_url,
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            audit_log_path=os.getenv("AUDIT_LOG_PATH", "").strip() or cls.audit_log_path,
            groq_timeout=float(os.getenv("GROQ_TIMEOUT_SECONDS") or cls.groq_timeout),
            groq_max_retries=int(os.getenv("GROQ_MAX_RETRIES") or cls.groq_max_retries),
        )
