from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.db import User, UserSettings


def init_db() -> None:
    settings = get_settings()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == settings.demo_admin_email).first()
        if not user:
            user = User(
                email=settings.demo_admin_email,
                full_name="SupportPilot Admin",
                hashed_password=hash_password(settings.demo_admin_password),
            )
            db.add(user)
            db.flush()
            db.add(UserSettings(user_id=user.id))
            db.commit()
    finally:
        db.close()
