import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, owned_or_404
from app.models import Appointment, User
from app.schemas import AppointmentIn, AppointmentOut

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.get("", response_model=list[AppointmentOut])
def list_appointments(upcoming: bool = False, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = select(Appointment).where(Appointment.user_id == user.id).order_by(Appointment.scheduled_at)
    if upcoming:
        q = q.where(Appointment.scheduled_at >= datetime.now(timezone.utc))
    return db.scalars(q).all()


@router.post("", response_model=AppointmentOut, status_code=201)
def create(body: AppointmentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    appt = Appointment(user_id=user.id, **body.model_dump())
    db.add(appt)
    db.commit()
    return appt


@router.put("/{appt_id}", response_model=AppointmentOut)
def update(appt_id: uuid.UUID, body: AppointmentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    appt = owned_or_404(db, Appointment, appt_id, user)
    for k, v in body.model_dump().items():
        setattr(appt, k, v)
    db.commit()
    return appt


@router.delete("/{appt_id}", status_code=204)
def delete(appt_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(owned_or_404(db, Appointment, appt_id, user))
    db.commit()
