
# 1. Define the request structure
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str =Field(
        min_length=1,
        max_length=500,
    )

    conversation_id: str | None

    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Controls the randomness of the response"
    )

class ChatResponse(BaseModel):
    reply: str
    conversation_id: str | None
    model: str
