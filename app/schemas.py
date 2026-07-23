from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict, Field


# ---------- Event ----------

class EventCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    date: datetime
    capacity: int = Field(..., gt=0)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    date: datetime
    capacity: int


class EventDetailOut(EventOut):
    registered_count: int
    spots_left: int


# ---------- Participant ----------

class ParticipantCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    email: EmailStr


class ParticipantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    name: str
    email: EmailStr
    checked_in: bool
