
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi_babel import _
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.api.deps.database import get_db
from app.models.users import Users
from app.schemas.user import UserCreate, UserResponse
from app.services.password import hash_password

router = APIRouter()


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
def register(
    user: UserCreate,
    db: Session = Depends(get_db),
):
    if duplicate_email(db, user.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=_("Email already exists"),
        )

    new_user = Users(
        name=user.name,
        email=user.email,
        password_hash=hash_password(user.password),
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=_("Email already exists"),
        )

    return new_user


def duplicate_email(db: Session, email: str) -> bool:
    return db.scalars(
        select(Users).where(Users.email == email)
    ).first() is not None
