import argparse
from getpass import getpass

from app.core.auth import hash_password
from app.db.database import Base, SessionLocal, engine
from app.db.models import User
from app.schemas.customer import LoginInput


def create_user(email: str, password: str) -> None:
    normalized_email = LoginInput(email=email, password=password).email
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters")

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == normalized_email).first():
            raise ValueError(f"An account already exists for {normalized_email}")
        db.add(User(email=normalized_email, password_hash=hash_password(password)))
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create an administrator login account.")
    parser.add_argument("--email", required=True)
    args = parser.parse_args()
    password = getpass("Password (minimum 12 characters): ")
    confirmation = getpass("Confirm password: ")
    if password != confirmation:
        parser.error("Passwords do not match")
    try:
        create_user(args.email, password)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"Created account for {args.email.strip().lower()}")
