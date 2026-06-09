"""Ручная проверка памяти: PYTHONPATH=. python tests/test_memory.py"""

from app.services.memory_service import MemoryService
from database.database import SessionLocal
from database.repositories.user_repository import ensure_admin_user


def main():
    db = SessionLocal()
    try:
        admin = ensure_admin_user(db)
        service = MemoryService()
        service.create(db, user_id=admin.id, text="User wants to buy a McLaren")
        rows = service.list_for_user(db, admin.id)
        for row in rows:
            print(row.id, row.category, row.memory)
    finally:
        db.close()


if __name__ == "__main__":
    main()
