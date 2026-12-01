from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    created_at: datetime
    settings: Any | None = None


class ConversationDetailsResponse(ConversationResponse):
    email: EmailStr
    name: str
