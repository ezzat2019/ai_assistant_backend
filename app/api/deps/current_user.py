from fastapi import Depends, HTTPException, status
from fastapi_babel import _
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps.database import get_db
from app.models.users import Users
from app.api.deps.auth import verify_authorization


def get_current_user(
    token_data: dict = Depends(verify_authorization),
    db: Session = Depends(get_db),
) -> Users:
    user = db.scalar(
        select(Users).where(Users.email == token_data["email"])
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=_("User not found"),
        )

    return user
