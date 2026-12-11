import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _now():
    return datetime.now(timezone.utc)


class _Base(Base):
    __abstract__ = True
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


def _fk_user():
    return mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True)


class User(_Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    language: Mapped[str] = mapped_column(String(5), default="en")  # en | hi | as
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class PatientProfile(_Base):
    __tablename__ = "patient_profiles"
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    date_of_birth: Mapped[str | None] = mapped_column(String(10), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    allow_sharing: Mapped[bool] = mapped_column(Boolean, default=False)


class MedicalDocument(_Base):
    __tablename__ = "medical_documents"
    user_id: Mapped[uuid.UUID] = _fk_user()
    filename: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(80))
    content_type: Mapped[str] = mapped_column(String(60))
    size_bytes: Mapped[int] = mapped_column(Integer)
    category: Mapped[str] = mapped_column(String(40), default="other", index=True)
    status: Mapped[str] = mapped_column(String(20), default="uploaded")  # uploaded|processing|processed|failed
    doc_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    status_note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)


class ExtractedRecord(_Base):
    __tablename__ = "extracted_records"
    user_id: Mapped[uuid.UUID] = _fk_user()
    document_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("medical_documents.id", ondelete="CASCADE"), index=True)
    test_name: Mapped[str] = mapped_column(String(200))
    value: Mapped[str | None] = mapped_column(String(80), nullable=True)
    unit: Mapped[str | None] = mapped_column(String(40), nullable=True)
    reference_range: Mapped[str | None] = mapped_column(String(80), nullable=True)
    page: Mapped[int | None] = mapped_column(Integer, nullable=True)


class HealthTimeline(_Base):
    __tablename__ = "health_timeline"
    user_id: Mapped[uuid.UUID] = _fk_user()
    event_type: Mapped[str] = mapped_column(String(30), index=True)  # report|consultation|appointment|custom
    category: Mapped[str | None] = mapped_column(String(40), nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    document_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("medical_documents.id", ondelete="SET NULL"), nullable=True)


class AISummary(_Base):
    __tablename__ = "ai_summaries"
    user_id: Mapped[uuid.UUID] = _fk_user()
    kind: Mapped[str] = mapped_column(String(30))  # explain|visit_ready
    content: Mapped[str] = mapped_column(Text)
    document_ids: Mapped[list] = mapped_column(JSON, default=list)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)


class Appointment(_Base):
    __tablename__ = "appointments"
    user_id: Mapped[uuid.UUID] = _fk_user()
    doctor_name: Mapped[str] = mapped_column(String(120))
    clinic: Mapped[str | None] = mapped_column(String(160), nullable=True)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class ChatSession(_Base):
    __tablename__ = "chat_sessions"
    user_id: Mapped[uuid.UUID] = _fk_user()
    title: Mapped[str] = mapped_column(String(160), default="New chat")


class ChatMessage(_Base):
    __tablename__ = "chat_messages"
    user_id: Mapped[uuid.UUID] = _fk_user()
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("chat_sessions.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(12))
    content: Mapped[str] = mapped_column(Text)
    sources: Mapped[list] = mapped_column(JSON, default=list)


class SharingPermission(_Base):
    __tablename__ = "sharing_permissions"
    user_id: Mapped[uuid.UUID] = _fk_user()
    summary_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("ai_summaries.id", ondelete="CASCADE"))
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class EmergencyInformation(_Base):
    __tablename__ = "emergency_information"
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    contact_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    allergies: Mapped[str | None] = mapped_column(Text, nullable=True)
    important_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


USER_OWNED = [ChatMessage, ChatSession, SharingPermission, AISummary, HealthTimeline, ExtractedRecord,
              Appointment, EmergencyInformation, PatientProfile, MedicalDocument]
