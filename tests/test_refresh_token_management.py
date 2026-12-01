import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.refresh_tokens import RefreshTokens
from app.models.user_sessions import UserSessions
from app.models.users import Users
from app.services.refresh_token import (
    AuthError,
    ForbiddenSessionError,
    create_session_with_tokens,
    hash_refresh_token,
    logout_specific_session,
    rotate_refresh_token,
)
from tests.conftest import login_payload


def _login(client: TestClient, user: Users, device_name: str = "iphone") -> dict:
    response = client.post(
        "/auth/login",
        json=login_payload(user, device_name=device_name),
        headers={"User-Agent": "pytest-agent"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["refresh_token"]
    return data


def _sync(db: Session) -> None:
    """Drop stale identity-map state after HTTP handlers commit elsewhere."""
    db.expire_all()


def test_login_creates_session(client: TestClient, db: Session, test_user: Users):
    tokens = _login(client, test_user, device_name="Pixel")
    _sync(db)

    sessions = db.scalars(
        select(UserSessions).where(UserSessions.user_id == test_user.id)
    ).all()
    assert len(sessions) == 1
    assert sessions[0].device_name == "Pixel"
    assert sessions[0].user_agent == "pytest-agent"
    assert sessions[0].revoked_at is None

    token_hash = hash_refresh_token(tokens["refresh_token"])
    row = db.scalar(select(RefreshTokens).where(RefreshTokens.token_hash == token_hash))
    assert row is not None
    assert row.used_at is None
    assert row.session_id == sessions[0].id


def test_refresh_rotation(client: TestClient, db: Session, test_user: Users):
    tokens = _login(client, test_user)
    old_refresh = tokens["refresh_token"]

    response = client.post(
        "/auth/refresh-token",
        json={"refresh_token": old_refresh},
    )
    assert response.status_code == 200, response.text
    new_tokens = response.json()
    assert new_tokens["refresh_token"] != old_refresh
    assert new_tokens["access_token"]
    _sync(db)

    old_row = db.scalar(
        select(RefreshTokens).where(
            RefreshTokens.token_hash == hash_refresh_token(old_refresh)
        )
    )
    new_row = db.scalar(
        select(RefreshTokens).where(
            RefreshTokens.token_hash == hash_refresh_token(new_tokens["refresh_token"])
        )
    )
    assert old_row is not None and old_row.used_at is not None
    assert new_row is not None and new_row.parent_id == old_row.id
    assert old_row.replaced_by_id == new_row.id


def test_refresh_reuse_revokes_session(client: TestClient, db: Session, test_user: Users):
    tokens = _login(client, test_user)
    old_refresh = tokens["refresh_token"]

    first = client.post("/auth/refresh-token", json={"refresh_token": old_refresh})
    assert first.status_code == 200
    new_refresh = first.json()["refresh_token"]

    reuse = client.post("/auth/refresh-token", json={"refresh_token": old_refresh})
    assert reuse.status_code == 401
    _sync(db)

    session = db.scalars(
        select(UserSessions).where(UserSessions.user_id == test_user.id)
    ).first()
    assert session is not None
    assert session.revoked_at is not None
    assert session.revoke_reason == "refresh_token_reuse"

    # New token from same session also becomes unusable after revoke
    again = client.post("/auth/refresh-token", json={"refresh_token": new_refresh})
    assert again.status_code == 401


def test_expired_refresh_token(db: Session, test_user: Users):
    pair = create_session_with_tokens(db, user=test_user, device_name="exp")
    row = db.scalar(
        select(RefreshTokens).where(
            RefreshTokens.token_hash == hash_refresh_token(pair.refresh_token)
        )
    )
    assert row is not None
    row.expires_at = row.created_at - timedelta(seconds=1)
    db.commit()

    try:
        rotate_refresh_token(db, pair.refresh_token)
        assert False, "expected AuthError"
    except AuthError:
        pass


def test_idle_expiration(db: Session, test_user: Users):
    pair = create_session_with_tokens(db, user=test_user, device_name="idle")
    session = db.scalars(
        select(UserSessions).where(UserSessions.user_id == test_user.id)
    ).first()
    assert session is not None
    session.idle_expires_at = session.created_at - timedelta(seconds=1)
    db.commit()

    try:
        rotate_refresh_token(db, pair.refresh_token)
        assert False, "expected AuthError"
    except AuthError:
        pass

    db.refresh(session)
    assert session.revoked_at is not None
    assert session.revoke_reason == "idle_expired"


def test_absolute_expiration(db: Session, test_user: Users):
    pair = create_session_with_tokens(db, user=test_user, device_name="abs")
    session = db.scalars(
        select(UserSessions).where(UserSessions.user_id == test_user.id)
    ).first()
    assert session is not None
    session.absolute_expires_at = session.created_at - timedelta(seconds=1)
    db.commit()

    try:
        rotate_refresh_token(db, pair.refresh_token)
        assert False, "expected AuthError"
    except AuthError:
        pass

    db.refresh(session)
    assert session.revoked_at is not None
    assert session.revoke_reason == "absolute_expired"


def test_logout(client: TestClient, db: Session, test_user: Users):
    tokens = _login(client, test_user)
    response = client.post(
        "/auth/logout",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert response.status_code == 200
    _sync(db)

    session = db.scalars(
        select(UserSessions).where(UserSessions.user_id == test_user.id)
    ).first()
    assert session is not None
    assert session.revoked_at is not None
    assert session.revoke_reason == "logout"

    again = client.post(
        "/auth/refresh-token",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert again.status_code == 401


def test_logout_all(client: TestClient, db: Session, test_user: Users):
    first = _login(client, test_user, device_name="a")
    _login(client, test_user, device_name="b")

    response = client.post(
        "/auth/logout-all",
        headers={"Authorization": f"Bearer {first['access_token']}"},
    )
    assert response.status_code == 200
    _sync(db)

    sessions = db.scalars(
        select(UserSessions).where(UserSessions.user_id == test_user.id)
    ).all()
    assert len(sessions) == 2
    assert all(s.revoked_at is not None for s in sessions)


def test_logout_specific_device(client: TestClient, db: Session, test_user: Users):
    first = _login(client, test_user, device_name="keep")
    second = _login(client, test_user, device_name="drop")
    _sync(db)

    sessions = {
        s.device_name: s
        for s in db.scalars(
            select(UserSessions).where(UserSessions.user_id == test_user.id)
        ).all()
    }
    drop_id = sessions["drop"].id

    response = client.post(
        f"/auth/logout-device/{drop_id}",
        headers={"Authorization": f"Bearer {first['access_token']}"},
    )
    assert response.status_code == 200
    _sync(db)

    db.refresh(sessions["drop"])
    db.refresh(sessions["keep"])
    assert sessions["drop"].revoked_at is not None
    assert sessions["keep"].revoked_at is None

    # keep device can still refresh
    keep_refresh = client.post(
        "/auth/refresh-token",
        json={"refresh_token": first["refresh_token"]},
    )
    assert keep_refresh.status_code == 200

    drop_refresh = client.post(
        "/auth/refresh-token",
        json={"refresh_token": second["refresh_token"]},
    )
    assert drop_refresh.status_code == 401


def test_change_password_revokes_sessions(client: TestClient, db: Session, test_user: Users):
    tokens = _login(client, test_user)
    response = client.put(
        "/auth/change-password",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
        json={
            "old_password": "password123",
            "new_password": "password456",
            "confirm_password": "password456",
        },
    )
    assert response.status_code == 200
    _sync(db)

    sessions = db.scalars(
        select(UserSessions).where(UserSessions.user_id == test_user.id)
    ).all()
    assert all(s.revoked_at is not None for s in sessions)

    refresh = client.post(
        "/auth/refresh-token",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh.status_code == 401


def test_cannot_logout_other_users_session(
    client: TestClient,
    db: Session,
    test_user: Users,
    second_user: Users,
):
    owner = _login(client, test_user, device_name="owner")
    other = _login(client, second_user, device_name="other")
    _sync(db)

    other_session = db.scalars(
        select(UserSessions).where(UserSessions.user_id == second_user.id)
    ).first()
    assert other_session is not None

    response = client.post(
        f"/auth/logout-device/{other_session.id}",
        headers={"Authorization": f"Bearer {owner['access_token']}"},
    )
    assert response.status_code == 403

    try:
        logout_specific_session(
            db,
            user_id=test_user.id,
            session_id=other_session.id,
        )
        assert False, "expected ForbiddenSessionError"
    except ForbiddenSessionError:
        pass

    # other session still usable
    still_ok = client.post(
        "/auth/refresh-token",
        json={"refresh_token": other["refresh_token"]},
    )
    assert still_ok.status_code == 200


def test_list_sessions_hides_secrets(client: TestClient, test_user: Users):
    tokens = _login(client, test_user, device_name="laptop")
    response = client.get(
        "/auth/sessions",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    assert len(body) >= 1
    assert "token" not in body[0]
    assert "token_hash" not in body[0]
    assert "refresh_token" not in body[0]
    assert body[0]["device_name"] == "laptop"


def test_concurrent_refresh_only_one_succeeds(db: Session, test_user: Users):
    pair = create_session_with_tokens(db, user=test_user, device_name="race")
    # Release the fixture connection so concurrent workers can borrow from the pool
    db.commit()
    results: list[str] = []
    errors: list[str] = []
    barrier = threading.Barrier(2)
    lock = threading.Lock()

    def worker():
        from app.core.database import SessionLocal

        local_db = SessionLocal()
        try:
            barrier.wait(timeout=5)
            rotate_refresh_token(local_db, pair.refresh_token)
            with lock:
                results.append("ok")
        except AuthError:
            with lock:
                errors.append("auth")
        except Exception as exc:  # pragma: no cover
            with lock:
                errors.append(type(exc).__name__)
        finally:
            local_db.rollback()
            local_db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(worker) for _ in range(2)]
        for future in futures:
            future.result(timeout=15)

    assert results.count("ok") == 1
    assert len(errors) == 1

    _sync(db)
    rows = db.scalars(
        select(RefreshTokens)
        .join(UserSessions, RefreshTokens.session_id == UserSessions.id)
        .where(UserSessions.user_id == test_user.id)
    ).all()
    used = [r for r in rows if r.used_at is not None]
    unused = [r for r in rows if r.used_at is None]
    assert len(used) == 1
    assert len(unused) == 1
