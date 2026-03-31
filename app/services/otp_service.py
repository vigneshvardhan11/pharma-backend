from datetime import datetime, timedelta
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.models import OtpStore
from app.utils.security import generate_otp
from config.settings import settings


def create_and_store_otp(admin_id: int, db: Session) -> str:
    # Invalidate any existing unused OTPs for this admin
    db.query(OtpStore).filter(
        OtpStore.admin_id == admin_id,
        OtpStore.is_used == False
    ).update({"is_used": True})
    db.commit()

    otp = generate_otp()
    expires_at = datetime.utcnow() + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

    record = OtpStore(
        admin_id=admin_id,
        otp_code=otp,
        expires_at=expires_at,
        is_used=False,
        retry_count=0
    )
    db.add(record)
    db.commit()
    return otp


def verify_otp(admin_id: int, otp_input: str, db: Session) -> bool:
    record = db.query(OtpStore).filter(
        OtpStore.admin_id == admin_id,
        OtpStore.is_used == False
    ).order_by(OtpStore.created_at.desc()).first()

    if not record:
        raise HTTPException(status_code=400, detail="No active OTP found. Please request a new one.")

    if record.retry_count >= settings.OTP_MAX_RETRIES:
        record.is_used = True
        db.commit()
        raise HTTPException(status_code=429, detail="Too many failed attempts. Please login again.")

    if datetime.utcnow() > record.expires_at:
        record.is_used = True
        db.commit()
        raise HTTPException(status_code=400, detail="OTP has expired. Please login again.")

    if record.otp_code != otp_input:
        record.retry_count += 1
        db.commit()
        remaining = settings.OTP_MAX_RETRIES - record.retry_count
        raise HTTPException(status_code=400, detail=f"Invalid OTP. {remaining} attempts remaining.")

    record.is_used = True
    db.commit()
    return True