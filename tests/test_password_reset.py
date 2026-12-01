from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.password_reset_tokens import PasswordResetTokens
from app.models.user_sessions import UserSessions
from app.models.users import Users
from app.services.email import outbox
from app.services.password import verify_password
from app.services.password_reset import hash_reset_code
from app.services.refresh_token import create_session_with_tokens
from tests.conftest import login_payload


def test_forgot_password_unknown_email_is_generic(client: TestClient):
    response = client.post(
        "/auth/forgot-password",
        json={"email": "missing_user@example.com"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "reset" in body["message"].lower() or "رمز" in body["message"]
    assert body.get("debug_code") is None
    assert outbox.last_for("missing_user@example.com") is None


def test_forgot_and_reset_password_flow(
    client: TestClient,
    db: Session,
    test_user: Users,
):
    create_session_with_tokens(db, user=test_user, device_name="before-reset")

    forgot = client.post(
        "/auth/forgot-password",
        json={"email": test_user.email},
    )
    assert forgot.status_code == 200, forgot.text
    body = forgot.json()
    code = body.get("debug_code")
    assert code
    assert outbox.last_for(test_user.email) is not None

    row = db.scalar(
        select(PasswordResetTokens)
        .where(PasswordResetTokens.user_id == test_user.id)
        .order_by(PasswordResetTokens.created_at.desc())
    )
    assert row is not None
    assert row.used_at is None
    assert row.code_hash == hash_reset_code(code)

    reset = client.post(
        "/auth/reset-password",
        json={
            "email": test_user.email,
            "code": code,
            "new_password": "newpass123",
            "confirm_password": "newpass123",
        },
    )
    assert reset.status_code == 200, reset.text

    db.expire_all()
    user = db.get(Users, test_user.id)
    assert user is not None
    assert verify_password("newpass123", user.password_hash)
    assert not verify_password("password123", user.password_hash)

    sessions = db.scalars(
        select(UserSessions).where(UserSessions.user_id == test_user.id)
    ).all()
    assert sessions
    assert all(s.revoked_at is not None for s in sessions)
    assert all(s.revoke_reason == "password_reset" for s in sessions)

    login = client.post(
        "/auth/login",
        json=login_payload(test_user, password="newpass123"),
    )
    assert login.status_code == 200


def test_reset_rejects_wrong_code(
    client: TestClient,
    db: Session,
    test_user: Users,
):
    forgot = client.post("/auth/forgot-password", json={"email": test_user.email})
    assert forgot.status_code == 200

    bad = client.post(
        "/auth/reset-password",
        json={
            "email": test_user.email,
            "code": "000000",
            "new_password": "newpass123",
            "confirm_password": "newpass123",
        },
    )
    assert bad.status_code == 400

    db.expire_all()
    row = db.scalar(
        select(PasswordResetTokens)
        .where(PasswordResetTokens.user_id == test_user.id)
        .order_by(PasswordResetTokens.created_at.desc())
    )
    assert row is not None
    assert row.attempts >= 1
    assert row.used_at is None


def test_reset_rejects_expired_code(
    client: TestClient,
    db: Session,
    test_user: Users,
):
    forgot = client.post("/auth/forgot-password", json={"email": test_user.email})
    code = forgot.json()["debug_code"]
    assert code

    row = db.scalar(
        select(PasswordResetTokens)
        .where(PasswordResetTokens.user_id == test_user.id)
        .order_by(PasswordResetTokens.created_at.desc())
    )
    assert row is not None
    row.expires_at = row.created_at - timedelta(seconds=1)
    db.commit()

    reset = client.post(
        "/auth/reset-password",
        json={
            "email": test_user.email,
            "code": code,
            "new_password": "newpass123",
            "confirm_password": "newpass123",
        },
    )
    assert reset.status_code == 400


def test_reset_code_single_use(
    client: TestClient,
    test_user: Users,
):
    forgot = client.post("/auth/forgot-password", json={"email": test_user.email})
    code = forgot.json()["debug_code"]
    assert code

    first = client.post(
        "/auth/reset-password",
        json={
            "email": test_user.email,
            "code": code,
            "new_password": "newpass123",
            "confirm_password": "newpass123",
        },
    )
    assert first.status_code == 200

    second = client.post(
        "/auth/reset-password",
        json={
            "email": test_user.email,
            "code": code,
            "new_password": "another456",
            "confirm_password": "another456",
        },
    )
    assert second.status_code == 400
