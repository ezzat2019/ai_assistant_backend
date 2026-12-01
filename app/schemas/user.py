from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# Re-export auth schemas for backward-compatible imports
from app.schemas.auth import (  # noqa: F401
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    RefreshResponse,
    RefreshTokenRequest,
)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    created_at: datetime


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
