from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import EmergencyInformation, PatientProfile, User
from app.schemas import EmergencyIO, EmergencyOut, ProfileIn, ProfileOut

router = APIRouter(tags=["profile"])


def _profile(db: Session, user: User) -> PatientProfile:
    p = db.scalar(select(PatientProfile).where(PatientProfile.user_id == user.id))
    if p is None:
        p = PatientProfile(user_id=user.id)
        db.add(p)
        db.flush()
    return p


def _out(user: User, p: PatientProfile) -> ProfileOut:
    return ProfileOut(email=user.email, full_name=user.full_name, language=user.language,
                      date_of_birth=p.date_of_birth, phone=p.phone, allow_sharing=p.allow_sharing)


@router.get("/profile", response_model=ProfileOut)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _profile(db, user)
    db.commit()
    return _out(user, p)


@router.put("/profile", response_model=ProfileOut)
def update_profile(body: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _profile(db, user)
    data = body.model_dump(exclude_unset=True)
    for k in ("full_name", "language"):
        if data.get(k) is not None:
            setattr(user, k, data[k])
    for k in ("date_of_birth", "phone", "allow_sharing"):
        if k in data:
            setattr(p, k, data[k])
    db.commit()
    return _out(user, p)


def _emergency(db: Session, user: User) -> EmergencyInformation:
    e = db.scalar(select(EmergencyInformation).where(EmergencyInformation.user_id == user.id))
    if e is None:
        e = EmergencyInformation(user_id=user.id)
        db.add(e)
        db.flush()
    return e


@router.get("/emergency", response_model=EmergencyOut)
def get_emergency(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    e = _emergency(db, user)
    db.commit()
    return EmergencyOut.model_validate(e)


@router.put("/emergency", response_model=EmergencyOut)
def update_emergency(body: EmergencyIO, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    e = _emergency(db, user)
    for k, v in body.model_dump().items():
        setattr(e, k, v)
    db.commit()
    return EmergencyOut.model_validate(e)
