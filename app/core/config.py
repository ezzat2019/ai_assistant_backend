"""Application settings loaded from environment variables."""

import os

from dotenv import load_dotenv

load_dotenv()


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


APP_ENV = (os.getenv("APP_ENV") or "development").strip().lower()

# Access / session tokens
ACCESS_TOKEN_EXPIRE_MINUTES = _int_env("ACCESS_TOKEN_EXPIRE_MINUTES", 15)
SESSION_IDLE_DAYS = _int_env("SESSION_IDLE_DAYS", 7)
SESSION_ABSOLUTE_DAYS = _int_env("SESSION_ABSOLUTE_DAYS", 30)
REFRESH_TOKEN_EXPIRE_DAYS = _int_env(
    "REFRESH_TOKEN_EXPIRE_DAYS",
    SESSION_ABSOLUTE_DAYS,
)

# Password reset OTP
PASSWORD_RESET_CODE_LENGTH = _int_env("PASSWORD_RESET_CODE_LENGTH", 6)
PASSWORD_RESET_EXPIRE_MINUTES = _int_env("PASSWORD_RESET_EXPIRE_MINUTES", 15)
PASSWORD_RESET_MAX_ATTEMPTS = _int_env("PASSWORD_RESET_MAX_ATTEMPTS", 5)
PASSWORD_RESET_RESEND_COOLDOWN_SECONDS = _int_env(
    "PASSWORD_RESET_RESEND_COOLDOWN_SECONDS",
    60,
)
