import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, owned_or_404
from app.models import HealthTimeline, User
from app.schemas import TimelineIn, TimelineOut

router = APIRouter(prefix="/timeline", tags=["timeline"])


@router.get("", response_model=list[TimelineOut])
def list_events(event_type: str | None = None, category: str | None = None,
                date_from: datetime | None = None, date_to: datetime | None = None,
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = select(HealthTimeline).where(HealthTimeline.user_id == user.id).order_by(HealthTimeline.event_date.desc())
    if event_type:
        q = q.where(HealthTimeline.event_type == event_type)
    if category:
        q = q.where(HealthTimeline.category == category)
    if date_from:
        q = q.where(HealthTimeline.event_date >= date_from)
    if date_to:
        q = q.where(HealthTimeline.event_date <= date_to)
    return db.scalars(q).all()


@router.post("", response_model=TimelineOut, status_code=201)
def create_event(body: TimelineIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ev = HealthTimeline(user_id=user.id, **body.model_dump())
    db.add(ev)
    db.commit()
    return ev


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(owned_or_404(db, HealthTimeline, event_id, user))
    db.commit()
