from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional

from app.models.database import get_db
from app.models.models import Admin
from app.services.otp_service import create_and_store_otp, verify_otp
from app.services.email_service import send_otp_email
from app.utils.security import hash_password
from app.utils.jwt import create_access_token, decode_token

router = APIRouter(prefix="/auth", tags=["Authentication"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


class AdminLoginRequest(BaseModel):
    email: EmailStr


class OtpVerifyRequest(BaseModel):
    admin_id: int
    otp: str


class AdminCreateRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


def get_current_admin(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> Admin:
    payload = decode_token(token)
    admin_id = payload.get("admin_id")
    if not admin_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    admin = db.query(Admin).filter_by(id=admin_id, is_active=True).first()
    if not admin:
        raise HTTPException(status_code=401, detail="Admin not found or deactivated")
    return admin


@router.post("/login")
def admin_login(data: AdminLoginRequest, db: Session = Depends(get_db)):
    admin = db.query(Admin).filter_by(email=data.email).first()

    if not admin:
        raise HTTPException(status_code=401, detail="Email not recognised. Contact your system administrator.")

    if not admin.is_active:
        raise HTTPException(status_code=403, detail="Account deactivated. Contact system administrator.")

    otp = create_and_store_otp(admin.id, db)
    send_otp_email(admin.email, otp, admin.full_name or "Admin")

    return {
        "message": "OTP sent to your registered email address",
        "admin_id": admin.id,
        "email_hint": f"{admin.email[:3]}***@{admin.email.split('@')[1]}"
    }


@router.post("/verify-otp")
def verify_admin_otp(data: OtpVerifyRequest, db: Session = Depends(get_db)):
    verify_otp(data.admin_id, data.otp, db)

    admin = db.query(Admin).filter_by(id=data.admin_id).first()
    if not admin:
        raise HTTPException(status_code=404, detail="Admin not found")

    token = create_access_token({"admin_id": admin.id, "email": admin.email})

    return {
        "access_token": token,
        "token_type": "bearer",
        "admin_id": admin.id,
        "email": admin.email
    }


@router.post("/resend-otp")
def resend_otp(admin_id: int, db: Session = Depends(get_db)):
    admin = db.query(Admin).filter_by(id=admin_id, is_active=True).first()
    if not admin:
        raise HTTPException(status_code=404, detail="Admin not found")

    otp = create_and_store_otp(admin.id, db)
    send_otp_email(admin.email, otp, admin.full_name or "Admin")

    return {"message": "New OTP sent to your registered email"}


@router.post("/admin/create")
def create_admin(data: AdminCreateRequest, db: Session = Depends(get_db)):
    existing = db.query(Admin).filter_by(email=data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Admin with this email already exists")

    admin = Admin(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        is_active=True
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)

    return {
        "message": "Admin created successfully",
        "admin_id": admin.id,
        "email": admin.email
    }


@router.get("/me")
def get_me(admin: Admin = Depends(get_current_admin)):
    return {
        "admin_id": admin.id,
        "email": admin.email,
        "full_name": admin.full_name
    }