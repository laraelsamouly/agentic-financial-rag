"""
Create all tables and seed the default demo user.

Usage:
    python init_db.py
"""

import database.models  # noqa: F401  (registers the models on Base)
from core.config import settings
from database.database import Base, SessionLocal, engine
from database.models import User

Base.metadata.create_all(bind=engine)

db = SessionLocal()
try:
    if db.get(User, settings.default_user_id) is None:
        db.add(
            User(
                id=settings.default_user_id,
                name="Demo User",
                email="demo@example.com",
                password_hash="not-used-in-demo",
            )
        )
        db.commit()
        print(f"Seeded default user {settings.default_user_id}")
finally:
    db.close()

print("Database tables created successfully!")
