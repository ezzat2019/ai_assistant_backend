from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.password_reset_tokens import PasswordResetTokens
from app.models.users import Users
from app.core.config import (
    PASSWORD_RESET_CODE_LENGTH,
    PASSWORD_RESET_EXPIRE_MINUTES,
    PASSWORD_RESET_MAX_ATTEMPTS,
    PASSWORD_RESET_RESEND_COOLDOWN_SECONDS,
)
from app.services.email import send_email
from app.services.password import hash_password
from app.services.refresh_token import revoke_all_user_sessions

load_dotenv()


class PasswordResetError(Exception):
    """Generic reset failure safe to map to HTTP 400."""


@dataclass(frozen=True)
class ForgotPasswordResult:
    """Always safe for clients; debug_code only in non-production."""

    debug_code: str | None = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _pepper() -> bytes:
    value = os.getenv("PASSWORD_RESET_PEPPER") or os.getenv("JWT_SECRET_KEY")
    if not value:
        raise RuntimeError("PASSWORD_RESET_PEPPER or JWT_SECRET_KEY must be set")
    return value.encode("utf-8")


def hash_reset_code(code: str) -> str:
    return hmac.new(_pepper(), code.encode("utf-8"), hashlib.sha256).hexdigest()


def generate_reset_code(length: int = PASSWORD_RESET_CODE_LENGTH) -> str:
    if length < 4 or length > 12:
        raise ValueError("invalid reset code length")
    upper = 10**length
    return f"{secrets.randbelow(upper):0{length}d}"


def _app_env() -> str:
    return (os.getenv("APP_ENV") or "production").strip().lower()


def _allow_debug_code() -> bool:
    return _app_env() in {"development", "dev", "test", "local"}


def _find_user_by_email(db: Session, email: str) -> Users | None:
    normalized = email.strip().lower()
    return db.scalar(
        select(Users).where(func.lower(Users.email) == normalized)
    )


def request_password_reset(db: Session, email: str) -> ForgotPasswordResult:
    """
    Create a short-lived OTP for the user if the email exists.

    Always returns a generic success payload to avoid account enumeration.
    """
    user = _find_user_by_email(db, email)
    if user is None:
        return ForgotPasswordResult()

    now = _utcnow()
    latest = db.scalar(
        select(PasswordResetTokens)
        .where(
            PasswordResetTokens.user_id == user.id,
            PasswordResetTokens.used_at.is_(None),
        )
        .order_by(PasswordResetTokens.created_at.desc())
        .limit(1)
    )
    if latest is not None:
        elapsed = (now - latest.created_at).total_seconds()
        if elapsed < PASSWORD_RESET_RESEND_COOLDOWN_SECONDS:
            return ForgotPasswordResult(
                debug_code=None,
            )

    db.execute(
        update(PasswordResetTokens)
        .where(
            PasswordResetTokens.user_id == user.id,
            PasswordResetTokens.used_at.is_(None),
        )
        .values(used_at=now)
    )

    code = generate_reset_code()
    row = PasswordResetTokens(
        user_id=user.id,
        code_hash=hash_reset_code(code),
        created_at=now,
        expires_at=now + timedelta(minutes=PASSWORD_RESET_EXPIRE_MINUTES),
        attempts=0,
    )
    db.add(row)
    db.commit()

    send_email(
        to=user.email,
        subject="Password reset code",
        body=(
            f"Your password reset code is: {code}\n\n"
            f"This code expires in {PASSWORD_RESET_EXPIRE_MINUTES} minutes.\n"
            "If you did not request this, you can ignore this email."
        ),
    )

    return ForgotPasswordResult(
        debug_code=code if _allow_debug_code() else None,
    )


def reset_password_with_code(
    db: Session,
    *,
    email: str,
    code: str,
    new_password: str,
) -> None:
    cleaned_code = code.strip()
    user = _find_user_by_email(db, email)
    if user is None:
        raise PasswordResetError("invalid_or_expired_code")

    try:
        row = db.scalar(
            select(PasswordResetTokens)
            .where(
                PasswordResetTokens.user_id == user.id,
                PasswordResetTokens.used_at.is_(None),
            )
            .order_by(PasswordResetTokens.created_at.desc())
            .limit(1)
            .with_for_update()
        )
        if row is None:
            raise PasswordResetError("invalid_or_expired_code")

        now = _utcnow()
        if row.expires_at <= now:
            row.used_at = now
            db.commit()
            raise PasswordResetError("invalid_or_expired_code")

        if row.attempts >= PASSWORD_RESET_MAX_ATTEMPTS:
            row.used_at = now
            db.commit()
            raise PasswordResetError("invalid_or_expired_code")

        if not hmac.compare_digest(row.code_hash, hash_reset_code(cleaned_code)):
            row.attempts += 1
            if row.attempts >= PASSWORD_RESET_MAX_ATTEMPTS:
                row.used_at = now
            db.commit()
            raise PasswordResetError("invalid_or_expired_code")

        user.password_hash = hash_password(new_password)
        row.used_at = now
        revoke_all_user_sessions(
            db,
            user.id,
            reason="password_reset",
            commit=False,
        )
        db.commit()
    except PasswordResetError:
        if db.in_transaction():
            db.rollback()
        raise
    except Exception:
        db.rollback()
        raise
