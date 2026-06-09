from database.database import SessionLocal, engine
from database.models import Base
from database.repositories.user_repository import ensure_admin_user


def main():
    try:
        from alembic import command
        from alembic.config import Config
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        cfg = Config(str(root / "alembic.ini"))
        command.upgrade(cfg, "head")
    except Exception:
        Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        admin = ensure_admin_user(db)
        print(f"Database initialized. Admin: {admin.username}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
