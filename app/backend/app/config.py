"""All settings come from environment variables (see .env.example)."""
import os
from dataclasses import dataclass
from functools import lru_cache


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    env: str = os.getenv("APP_ENV", "dev")
    database_url: str = os.getenv("DATABASE_URL", "postgresql+psycopg://zerofile:zerofile@localhost:5432/zerofile")
    jwt_secret: str = os.getenv("JWT_SECRET", "change-me-in-production-please-32chars")
    jwt_minutes: int = int(os.getenv("JWT_MINUTES", "60"))
    otp_dev_mode: bool = _bool("OTP_DEV_MODE", True)          # dev: OTP is always 123456 and returned in the response
    otp_ttl_minutes: int = int(os.getenv("OTP_TTL_MINUTES", "5"))
    otp_max_per_hour: int = int(os.getenv("OTP_MAX_PER_HOUR", "5"))
    cors_origins: str = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:8080")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "claude-sonnet-5-5")
    razorpay_key_id: str = os.getenv("RAZORPAY_KEY_ID", "")
    razorpay_key_secret: str = os.getenv("RAZORPAY_KEY_SECRET", "")
    razorpay_webhook_secret: str = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
    seed_demo: bool = _bool("SEED_DEMO", True)
    default_tax_year: str = os.getenv("DEFAULT_TAX_YEAR", "2025-26")

    @property
    def is_dev(self) -> bool:
        return self.env == "dev"


@lru_cache
def get_settings() -> Settings:
    return Settings()
