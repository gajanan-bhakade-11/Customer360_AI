from sqlalchemy.orm import Session

from app.core.auth import hash_password
from app.db.models import User
from app.schemas.customer import LoginInput


def ensure_initial_admin(
    db: Session,
    email: str | None,
    password: str | None,
) -> None:
    if email is None and password is None:
        return
    if not email or not password:
        raise RuntimeError("Set both INITIAL_ADMIN_EMAIL and INITIAL_ADMIN_PASSWORD.")
    if len(password) < 12:
        raise RuntimeError("INITIAL_ADMIN_PASSWORD must be at least 12 characters.")

    normalized_email = LoginInput(email=email, password=password).email
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing is None:
        db.add(User(email=normalized_email, password_hash=hash_password(password)))
        db.commit()
