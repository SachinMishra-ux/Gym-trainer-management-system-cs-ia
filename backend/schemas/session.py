from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator

ALLOWED_CREATE_STATUSES = {"scheduled", "completed"}


class SessionBase(BaseModel):
    client_id: int
    date: str
    start_time: str
    gym_location: str
    body_part: str
    status: str
    original_session_id: Optional[int] = None
    notes: Optional[str] = None


class SessionCreate(BaseModel):
    client_id: int = Field(..., gt=0, description="Existing client ID")
    date: str = Field(..., description="Session date in YYYY-MM-DD format")
    start_time: str = Field(..., description="Session start time in HH:MM (24-hour) format")
    gym_location: str = Field(..., min_length=1, description="Gym where session occurs")
    body_part: str = Field(..., min_length=1, description="Body part trained")
    status: str = Field(default="scheduled", description="Initial session status (scheduled or completed)")
    notes: Optional[str] = None

    @field_validator("date")
    @classmethod
    def validate_date(cls, v: str) -> str:
        v_clean = v.strip()
        try:
            datetime.strptime(v_clean, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Date must be a valid calendar date in YYYY-MM-DD format.")
        return v_clean

    @field_validator("start_time")
    @classmethod
    def validate_start_time(cls, v: str) -> str:
        v_clean = v.strip()
        try:
            parsed = datetime.strptime(v_clean, "%H:%M")
        except ValueError:
            raise ValueError("Start time must be a valid 24-hour time in HH:MM format.")
        return parsed.strftime("%H:%M")

    @field_validator("gym_location")
    @classmethod
    def validate_gym_location(cls, v: str) -> str:
        v_clean = v.strip()
        if not v_clean:
            raise ValueError("Gym location cannot be empty.")
        return v_clean

    @field_validator("body_part")
    @classmethod
    def validate_body_part(cls, v: str) -> str:
        v_clean = v.strip()
        if not v_clean:
            raise ValueError("Body part cannot be empty.")
        return v_clean

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        v_clean = v.strip().lower()
        if v_clean not in ALLOWED_CREATE_STATUSES:
            raise ValueError("Status for a new session must be 'scheduled' or 'completed'.")
        return v_clean


class SessionCompleteRequest(BaseModel):
    notes: Optional[str] = None


class SessionResponse(SessionBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
