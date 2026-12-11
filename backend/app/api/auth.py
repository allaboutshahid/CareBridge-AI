from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_token, hash_password, verify_password
from app.models import USER_OWNED, EmergencyInformation, MedicalDocument, PatientProfile, User
from app.schemas import LoginIn, PasswordChangeIn, RegisterIn, TokenOut, UserOut
from app.utils.files import delete_stored_file
from app.utils.ratelimit import rate_limit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=201, dependencies=[Depends(rate_limit(10, 60))])
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(email=email, password_hash=hash_password(body.password),
                full_name=body.full_name, language=body.language)
    db.add(user)
    db.flush()
    db.add(PatientProfile(user_id=user.id))
    db.add(EmergencyInformation(user_id=user.id))
    db.commit()
    return TokenOut(access_token=create_token(str(user.id)), user=user)


@router.post("/login", response_model=TokenOut, dependencies=[Depends(rate_limit(10, 60))])
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return TokenOut(access_token=create_token(str(user.id)), user=user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.put("/password", status_code=204, dependencies=[Depends(rate_limit(10, 60))])
def change_password(body: PasswordChangeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    user.password_hash = hash_password(body.new_password)
    db.commit()
    return Response(status_code=204)


@router.delete("/me", status_code=204)
def delete_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Permanently delete the account, all rows and all stored files."""
    for doc in db.scalars(select(MedicalDocument).where(MedicalDocument.user_id == user.id)):
        delete_stored_file(doc.stored_name)
    for model in USER_OWNED:
        db.query(model).filter(model.user_id == user.id).delete()
    db.delete(user)
    db.commit()
    return Response(status_code=204)
