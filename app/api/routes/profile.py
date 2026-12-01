
from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps.current_user import get_current_user
from app.api.deps.database import get_db
from app.models.users import Users
from app.core.pagination import PaginatedResponse, PaginationParams, get_pagination, paginate
from app.schemas.user import UserResponse

router = APIRouter()


@router.get("/all_users", response_model=PaginatedResponse[UserResponse])
def get_all_users(
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db),
    pagination: PaginationParams = Depends(get_pagination),
):
    stmt = select(Users).order_by(Users.created_at.desc(), Users.id.desc())
    return paginate(db, stmt, pagination)


@router.get("/", response_model=UserResponse)
def get_profile(
    current_user: Users = Depends(get_current_user),
):
    return current_user


@router.put("/", response_model=UserResponse)
def update_user(
    name: str,
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.name = name
    db.commit()
    db.refresh(current_user)
    return current_user


@router.delete("/", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.delete(current_user)
    db.commit()
