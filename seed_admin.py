import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.models.database import SessionLocal, create_tables
from app.models.models import Admin
from app.utils.security import hash_password

# ─────────────────────────────────────────
# CHANGE THESE TO YOUR DETAILS
# ─────────────────────────────────────────
ADMIN_EMAIL    = "21eg112a20@gmail.com"
ADMIN_PASSWORD = "vigneshvardhan@1137"
ADMIN_NAME     = "vigneshvardhan"
# ─────────────────────────────────────────

def seed():
    create_tables()
    db = SessionLocal()

    existing = db.query(Admin).filter_by(email=ADMIN_EMAIL).first()
    if existing:
        print(f"Admin already exists: {ADMIN_EMAIL}")
        db.close()
        return

    admin = Admin(
        email=ADMIN_EMAIL,
        password_hash=hash_password(ADMIN_PASSWORD),
        full_name=ADMIN_NAME,
        is_active=True
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)

    print(f"Admin created successfully!")
    print(f"Email    : {ADMIN_EMAIL}")
    print(f"Admin ID : {admin.id}")
    print(f"Name     : {ADMIN_NAME}")
    print(f"Password : {ADMIN_PASSWORD}")
    db.close()

if __name__ == "__main__":
    seed()