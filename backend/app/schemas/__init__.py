import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Lang = Literal["en", "hi", "as"]
Category = Literal["lab_report", "prescription", "imaging", "discharge_summary", "consultation_note", "other"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=120)
    language: Lang = "en"


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class PasswordChangeIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(ORM):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    language: Lang


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class DocumentOut(ORM):
    id: uuid.UUID
    filename: str
    content_type: str
    size_bytes: int
    category: str
    status: str
    doc_type: str | None
    status_note: str | None
    created_at: datetime


class RecordOut(ORM):
    id: uuid.UUID
    test_name: str
    value: str | None
    unit: str | None
    reference_range: str | None
    page: int | None


class DocumentDetail(DocumentOut):
    extracted_text: str | None
    pages: list[str]
    dates: list[str]
    records: list[RecordOut]


class AppointmentIn(BaseModel):
    doctor_name: str = Field(min_length=1, max_length=120)
    clinic: str | None = Field(default=None, max_length=160)
    scheduled_at: datetime
    notes: str | None = Field(default=None, max_length=2000)


class AppointmentOut(AppointmentIn, ORM):
    id: uuid.UUID


class TimelineIn(BaseModel):
    event_type: Literal["consultation", "appointment", "custom"] = "custom"
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    event_date: datetime


class TimelineOut(ORM):
    id: uuid.UUID
    event_type: str
    category: str | None
    title: str
    description: str | None
    event_date: datetime
    document_id: uuid.UUID | None


class ProfileIn(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    language: Lang | None = None
    date_of_birth: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    phone: str | None = Field(default=None, max_length=30)
    allow_sharing: bool | None = None


class ProfileOut(BaseModel):
    email: EmailStr
    full_name: str
    language: Lang
    date_of_birth: str | None
    phone: str | None
    allow_sharing: bool


class EmergencyIO(ORM):
    contact_name: str | None = Field(default=None, max_length=120)
    contact_phone: str | None = Field(default=None, max_length=30)
    allergies: str | None = Field(default=None, max_length=2000)
    important_info: str | None = Field(default=None, max_length=2000)
    notes: str | None = Field(default=None, max_length=2000)


class EmergencyOut(EmergencyIO):
    disclaimer: str = ("User-provided information. It may be incomplete or outdated and is not "
                       "verified clinical information.")


class ShareIn(BaseModel):
    summary_id: uuid.UUID
    consent: bool
    hours_valid: int = Field(default=24, ge=1, le=168)


class ShareOut(BaseModel):
    id: uuid.UUID
    token: str
    expires_at: datetime


class SharedSummaryOut(BaseModel):
    content: str
    is_demo: bool
    expires_at: datetime
    disclaimer: str = "Educational/organizational summary only. Not medical advice."


class ExplainIn(BaseModel):
    document_id: uuid.UUID
    language: Lang = "en"


class ValueOut(BaseModel):
    test_name: str
    value: str | None
    unit: str | None
    reference_range: str | None
    position: str


class TermOut(BaseModel):
    term: str
    meaning: str


class ExplainOut(BaseModel):
    summary_id: uuid.UUID
    content: str
    is_demo: bool
    values: list[ValueOut]
    terms: list[TermOut]
    disclaimer: str


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    session_id: uuid.UUID | None = None
    document_ids: list[uuid.UUID] | None = None
    language: Lang = "en"


class SourceOut(BaseModel):
    n: int
    document_id: uuid.UUID
    filename: str
    page: int | None
    excerpt: str


class ChatOut(BaseModel):
    session_id: uuid.UUID
    answer: str
    sources: list[SourceOut]
    is_demo: bool
    disclaimer: str


class TranslateIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    target_language: Lang


class TranslateOut(BaseModel):
    text: str
    is_demo: bool


class VisitReadyIn(BaseModel):
    document_ids: list[uuid.UUID] = Field(min_length=1, max_length=10)
    language: Lang = "en"


class SummaryOut(ORM):
    id: uuid.UUID
    kind: str
    content: str
    is_demo: bool
    document_ids: list[str]
    created_at: datetime
    updated_at: datetime


class SummaryUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=20000)


class ShareListItem(ORM):
    id: uuid.UUID
    summary_id: uuid.UUID
    token: str
    expires_at: datetime
    revoked: bool
