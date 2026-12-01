
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi_babel import _
from sqlalchemy.orm import Session

from app.api.deps.current_user import get_current_user
from app.api.deps.database import get_db
from app.models.users import Users
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    RefreshResponse,
    RefreshTokenRequest,
    ResetPasswordRequest,
    SessionResponse,
)
from app.services.password import hash_password, verify_password
from app.services.password_reset import (
    PasswordResetError,
    request_password_reset,
    reset_password_with_code,
)
from app.services.refresh_token import (
    AuthError,
    ForbiddenSessionError,
    create_session_with_tokens,
    list_active_sessions,
    logout_current_session,
    logout_specific_session,
    revoke_all_user_sessions,
    rotate_refresh_token,
)

router = APIRouter()


def _auth_http_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=_("Invalid or expired refresh token"),
    )


@router.post("/login", response_model=LoginResponse)
def login(
    body: LoginRequest,
    db: Session = Depends(get_db),
    user_agent: str | None = Header(
        default=None,
        alias="User-Agent",
        include_in_schema=False,
    ),
):
    from sqlalchemy import select

    user = db.scalar(select(Users).where(Users.email == body.email))

    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_("Invalid email or password"),
        )

    pair = create_session_with_tokens(
        db,
        user=user,
        device_name=body.device_name,
        user_agent=user_agent,
    )
    return LoginResponse(
        access_token=pair.access_token,
        refresh_token=pair.refresh_token,
        token_type=pair.token_type,
    )


@router.post("/refresh-token", response_model=RefreshResponse)
def refresh_token(
    body: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    try:
        pair = rotate_refresh_token(db, body.refresh_token)
    except AuthError:
        raise _auth_http_error() from None

    return RefreshResponse(
        access_token=pair.access_token,
        refresh_token=pair.refresh_token,
        token_type=pair.token_type,
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    body: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    try:
        logout_current_session(db, body.refresh_token)
    except AuthError:
        raise _auth_http_error() from None

    return MessageResponse(message=_("Logged out successfully"))


@router.post("/logout-all", response_model=MessageResponse)
def logout_all(
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    revoke_all_user_sessions(
        db,
        current_user.id,
        reason="logout_all",
    )
    return MessageResponse(message=_("Logged out from all devices"))


@router.post("/logout-device/{session_id}", response_model=MessageResponse)
def logout_device(
    session_id: UUID,
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        logout_specific_session(
            db,
            user_id=current_user.id,
            session_id=session_id,
        )
    except ForbiddenSessionError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=_("Forbidden"),
        ) from None
    except AuthError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=_("Session not found"),
        ) from None

    return MessageResponse(message=_("Device logged out successfully"))


@router.get("/sessions", response_model=list[SessionResponse])
def get_sessions(
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_active_sessions(db, current_user.id)


@router.put("/change-password", response_model=MessageResponse)
def change_password(
    body: ChangePasswordRequest,
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.old_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_("Old password is incorrect"),
        )

    if body.new_password != body.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_("Passwords do not match"),
        )

    current_user.password_hash = hash_password(body.new_password)
    revoke_all_user_sessions(
        db,
        current_user.id,
        reason="password_changed",
        commit=False,
    )

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return MessageResponse(message=_("Password changed successfully"))


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(
    body: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    result = request_password_reset(db, body.email)
    return ForgotPasswordResponse(
        message=_("If the email exists, a reset code has been sent"),
        debug_code=result.debug_code,
    )


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    body: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    if body.new_password != body.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_("Passwords do not match"),
        )

    try:
        reset_password_with_code(
            db,
            email=body.email,
            code=body.code,
            new_password=body.new_password,
        )
    except PasswordResetError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_("Invalid or expired reset code"),
        ) from None

    return MessageResponse(message=_("Password reset successfully"))
