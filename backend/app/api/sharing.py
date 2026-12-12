import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, owned_or_404
from app.models import AISummary, PatientProfile, SharingPermission, User
from app.schemas import ShareIn, ShareListItem, ShareOut, SharedSummaryOut

router = APIRouter(prefix="/sharing", tags=["sharing"])


@router.post("", response_model=ShareOut, status_code=201)
def create_share(body: ShareIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not body.consent:
        raise HTTPException(400, "Explicit consent is required to share information")
    profile = db.scalar(select(PatientProfile).where(PatientProfile.user_id == user.id))
    if not (profile and profile.allow_sharing):
        raise HTTPException(403, "Turn on sharing in Settings before creating a share link")
    owned_or_404(db, AISummary, body.summary_id, user)
    perm = SharingPermission(user_id=user.id, summary_id=body.summary_id, token=secrets.token_urlsafe(32),
                             expires_at=datetime.now(timezone.utc) + timedelta(hours=body.hours_valid))
    db.add(perm)
    db.commit()
    return perm


@router.get("", response_model=list[ShareListItem])
def list_shares(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(select(SharingPermission).where(SharingPermission.user_id == user.id)
                      .order_by(SharingPermission.created_at.desc())).all()


@router.get("/{token}", response_model=SharedSummaryOut)
def view_shared(token: str, db: Session = Depends(get_db)):
    """Public, but only for a valid, unexpired, unrevoked token."""
    perm = db.scalar(select(SharingPermission).where(SharingPermission.token == token))
    if perm is None or perm.revoked:
        raise HTTPException(404, "Link not found")
    expires = perm.expires_at if perm.expires_at.tzinfo else perm.expires_at.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        raise HTTPException(410, "Link expired")
    summary = db.get(AISummary, perm.summary_id)
    return SharedSummaryOut(content=summary.content, is_demo=summary.is_demo, expires_at=expires)


@router.delete("/{share_id}", status_code=204)
def revoke_share(share_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    owned_or_404(db, SharingPermission, share_id, user).revoked = True
    db.commit()
    return Response(status_code=204)
