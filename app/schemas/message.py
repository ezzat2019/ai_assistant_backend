from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    content: str
    role: str
    created_at: datetime
    conversation_id: int
    user_id: int


class GenerateMessageResponse(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=500,
    )
    timestamp: str | None = Field(
        default=None,
        description="Optional timestamp for the message"
    )
    time_ago: str | None = Field(
        default=None,
        description="Optional time ago for the message"
    )
