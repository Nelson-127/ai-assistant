from sqlalchemy.orm import Session

from app.core.config import ADMIN_PASSWORD, ADMIN_USERNAME
from app.core.security import hash_password
from database.models import User


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.query(User).filter(User.username == username).first()


def create_user(
    db: Session,
    username: str,
    display_name: str,
    password: str,
    role: str = "user",
) -> User:
    user = User(
        username=username,
        display_name=display_name,
        password_hash=hash_password(password),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def ensure_admin_user(db: Session) -> User:
    admin = get_user_by_username(db, ADMIN_USERNAME)
    if admin:
        return admin
    return create_user(
        db,
        username=ADMIN_USERNAME,
        display_name="Администратор",
        password=ADMIN_PASSWORD,
        role="admin",
    )
