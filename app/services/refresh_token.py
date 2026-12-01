from __future__ import annotations

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.refresh_tokens import RefreshTokens
from app.models.user_sessions import UserSessions
from app.models.users import Users
from app.core.config import (
    REFRESH_TOKEN_EXPIRE_DAYS,
    SESSION_ABSOLUTE_DAYS,
    SESSION_IDLE_DAYS,
)
from app.services.jwt import create_access_token


class AuthError(Exception):
    """Generic auth failure safe to map to HTTP 401."""


class ForbiddenSessionError(Exception):
    """User tried to act on another user's session."""


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _access_claims(user: Users) -> dict:
    return {"email": user.email, "name": user.name, "sub": str(user.id)}


def create_session_with_tokens(
    db: Session,
    *,
    user: Users,
    device_name: str | None = None,
    user_agent: str | None = None,
) -> TokenPair:
    now = _utcnow()
    session = UserSessions(
        id=uuid.uuid4(),
        user_id=user.id,
        device_name=device_name,
        user_agent=user_agent,
        created_at=now,
        last_used_at=now,
        idle_expires_at=now + timedelta(days=SESSION_IDLE_DAYS),
        absolute_expires_at=now + timedelta(days=SESSION_ABSOLUTE_DAYS),
    )
    db.add(session)
    db.flush()

    raw_refresh = generate_refresh_token()
    token_row = RefreshTokens(
        session_id=session.id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(token_row)
    db.commit()

    return TokenPair(
        access_token=create_access_token(_access_claims(user)),
        refresh_token=raw_refresh,
    )


def _session_is_usable(session: UserSessions, now: datetime) -> bool:
    if session.revoked_at is not None:
        return False
    if now >= session.absolute_expires_at:
        return False
    if now >= session.idle_expires_at:
        return False
    return True


def _touch_session(session: UserSessions, now: datetime) -> None:
    session.last_used_at = now
    session.idle_expires_at = now + timedelta(days=SESSION_IDLE_DAYS)


def revoke_session(
    db: Session,
    session: UserSessions,
    *,
    reason: str,
    commit: bool = True,
) -> None:
    if session.revoked_at is None:
        session.revoked_at = _utcnow()
        session.revoke_reason = reason
    if commit:
        db.commit()


def revoke_all_user_sessions(
    db: Session,
    user_id: int,
    *,
    reason: str,
    commit: bool = True,
) -> int:
    now = _utcnow()
    sessions = db.scalars(
        select(UserSessions).where(
            UserSessions.user_id == user_id,
            UserSessions.revoked_at.is_(None),
        )
    ).all()
    for session in sessions:
        session.revoked_at = now
        session.revoke_reason = reason
    if commit:
        db.commit()
    return len(sessions)


def list_active_sessions(db: Session, user_id: int) -> list[UserSessions]:
    now = _utcnow()
    sessions = db.scalars(
        select(UserSessions)
        .where(
            UserSessions.user_id == user_id,
            UserSessions.revoked_at.is_(None),
            UserSessions.absolute_expires_at > now,
            UserSessions.idle_expires_at > now,
        )
        .order_by(UserSessions.last_used_at.desc())
    ).all()
    return list(sessions)


def logout_current_session(db: Session, raw_refresh_token: str) -> None:
    token_hash = hash_refresh_token(raw_refresh_token)

    try:
        row = db.scalar(
            select(RefreshTokens)
            .options(selectinload(RefreshTokens.session))
            .where(RefreshTokens.token_hash == token_hash)
            .with_for_update()
        )
        if row is None:
            raise AuthError("invalid_refresh_token")

        session = row.session
        if session is None:
            raise AuthError("invalid_refresh_token")

        revoke_session(db, session, reason="logout", commit=True)
    except AuthError:
        if db.in_transaction():
            db.rollback()
        raise


def logout_specific_session(
    db: Session,
    *,
    user_id: int,
    session_id: uuid.UUID,
) -> None:
    try:
        session = db.scalar(
            select(UserSessions)
            .where(UserSessions.id == session_id)
            .with_for_update()
        )
        if session is None:
            raise AuthError("session_not_found")
        if session.user_id != user_id:
            raise ForbiddenSessionError("forbidden_session")
        if session.revoked_at is not None:
            return
        revoke_session(db, session, reason="logout_device", commit=True)
    except (AuthError, ForbiddenSessionError):
        if db.in_transaction():
            db.rollback()
        raise


def rotate_refresh_token(db: Session, raw_refresh_token: str) -> TokenPair:
    """
    Validate refresh token, rotate it, and issue a new access token.

    Uses SELECT ... FOR UPDATE on the token row to serialize concurrent refresh.
    Reuse of an already-used token revokes the whole session.
    """
    now = _utcnow()
    token_hash = hash_refresh_token(raw_refresh_token)
    new_raw: str | None = None
    user: Users | None = None

    try:
        row = db.scalar(
            select(RefreshTokens)
            .options(
                selectinload(RefreshTokens.session).selectinload(UserSessions.user)
            )
            .where(RefreshTokens.token_hash == token_hash)
            .with_for_update()
        )

        if row is None:
            raise AuthError("invalid_refresh_token")

        session = row.session
        if session is None:
            raise AuthError("invalid_refresh_token")

        # Lock session row as well for consistent revoke under concurrency
        session = db.scalar(
            select(UserSessions)
            .where(UserSessions.id == session.id)
            .with_for_update()
        )
        if session is None:
            raise AuthError("invalid_refresh_token")

        user = db.get(Users, session.user_id)
        if user is None:
            raise AuthError("invalid_refresh_token")

        # Reuse detection: token already consumed
        if row.used_at is not None:
            revoke_session(db, session, reason="refresh_token_reuse", commit=True)
            raise AuthError("refresh_token_reuse")

        if row.expires_at <= now:
            raise AuthError("invalid_refresh_token")

        if not _session_is_usable(session, now):
            if session.revoked_at is None:
                reason = (
                    "absolute_expired"
                    if now >= session.absolute_expires_at
                    else "idle_expired"
                )
                revoke_session(db, session, reason=reason, commit=True)
            raise AuthError("invalid_refresh_token")

        # Rotate
        new_raw = generate_refresh_token()
        new_row = RefreshTokens(
            session_id=session.id,
            token_hash=hash_refresh_token(new_raw),
            parent_id=row.id,
            expires_at=min(
                now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
                session.absolute_expires_at,
            ),
        )
        db.add(new_row)
        db.flush()

        row.used_at = now
        row.replaced_by_id = new_row.id
        _touch_session(session, now)

        db.commit()
    except AuthError:
        # Release any FOR UPDATE locks when rejecting without a successful commit
        if db.in_transaction():
            db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

    assert user is not None and new_raw is not None
    return TokenPair(
        access_token=create_access_token(_access_claims(user)),
        refresh_token=new_raw,
    )
