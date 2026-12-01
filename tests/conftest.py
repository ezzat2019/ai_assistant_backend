import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.main import app
from app.models.password_reset_tokens import PasswordResetTokens
from app.models.refresh_tokens import RefreshTokens
from app.models.user_sessions import UserSessions
from app.models.users import Users
from app.core.database import SessionLocal
from app.services.email import outbox
from app.services.password import hash_password


def _delete_user_cascade(db: Session, user_id: int) -> None:
    """Hard-delete a test user and related auth rows without ORM nulling FKs."""
    db.execute(
        delete(PasswordResetTokens).where(PasswordResetTokens.user_id == user_id)
    )
    session_ids = list(
        db.scalars(select(UserSessions.id).where(UserSessions.user_id == user_id)).all()
    )
    if session_ids:
        # Clear self-FKs first so token rows can be deleted safely
        db.execute(
            RefreshTokens.__table__.update()
            .where(RefreshTokens.session_id.in_(session_ids))
            .values(parent_id=None, replaced_by_id=None)
        )
        db.execute(
            delete(RefreshTokens).where(RefreshTokens.session_id.in_(session_ids))
        )
        db.execute(delete(UserSessions).where(UserSessions.user_id == user_id))
    db.execute(delete(Users).where(Users.id == user_id))
    db.commit()


@pytest.fixture()
def db() -> Session:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture()
def client() -> TestClient:
    outbox.clear()
    with TestClient(app) as test_client:
        yield test_client
    outbox.clear()


@pytest.fixture()
def test_user(db: Session):
    email = f"rt_{uuid.uuid4().hex[:12]}@example.com"
    user = Users(
        name="Refresh Test User",
        email=email,
        password_hash=hash_password("password123"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    user_id = user.id
    yield user
    try:
        _delete_user_cascade(db, user_id)
    except Exception:
        db.rollback()
        _delete_user_cascade(db, user_id)


@pytest.fixture()
def second_user(db: Session):
    email = f"rt2_{uuid.uuid4().hex[:12]}@example.com"
    user = Users(
        name="Second User",
        email=email,
        password_hash=hash_password("password123"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    user_id = user.id
    yield user
    try:
        _delete_user_cascade(db, user_id)
    except Exception:
        db.rollback()
        _delete_user_cascade(db, user_id)


def login_payload(
    user: Users, password: str = "password123", device_name: str = "test"
) -> dict:
    return {
        "email": user.email,
        "password": password,
        "device_name": device_name,
    }
