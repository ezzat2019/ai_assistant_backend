from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    project_id: int
    role: str
    joined_at: datetime
    is_active: bool
