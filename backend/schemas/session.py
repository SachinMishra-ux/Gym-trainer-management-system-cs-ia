from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class SessionBase(BaseModel):
    client_id: int
    date: str
    start_time: str
    gym_location: str
    body_part: str
    status: str
    original_session_id: Optional[int] = None
    notes: Optional[str] = None


class SessionResponse(SessionBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
