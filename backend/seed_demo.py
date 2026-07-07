"""Seed a demo user into the database (SQLite or Supabase)."""
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

# Force local SQLite for demo seeding if DB_MODE is not set
os.environ.setdefault("DB_MODE", "local")
os.environ.setdefault("LOCAL_DB_URL", "sqlite+aiosqlite:///./mip_demo.db")

from mip.core.database import engine, Base, AsyncSessionLocal
from mip.core.security import hash_password
from mip.models.user import User, Organization
from mip.models.meeting import Meeting, Speaker, TranscriptSegment, Task, Email, MeetingMemory

from sqlalchemy import select


async def init():
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[ok] Tables created")

    async with AsyncSessionLocal() as db:
        # Check if user already exists
        result = await db.execute(
            select(User).where(User.email == "riccardo.gaetti@gmail.com")
        )
        existing = result.scalar_one_or_none()
        if existing:
            print(f"[skip] User already exists: {existing.email}")
            return

        # Create default organization
        result = await db.execute(select(Organization).limit(1))
        org = result.scalar_one_or_none()
        if not org:
            org = Organization(name="Demo Org", slug="demo-org")
            db.add(org)
            await db.flush()
            print(f"[ok] Created organization: {org.name}")

        # Create demo user
        user = User(
            email="riccardo.gaetti@gmail.com",
            full_name="Riccardo Gaetti",
            hashed_password=hash_password("admin123"),
            role="admin",
            is_active=True,
            is_verified=True,
            organization_id=org.id,
        )
        db.add(user)
        await db.flush()
        print(f"[ok] Created user: {user.email} (role={user.role})")
        await db.commit()
        print("[done] Demo user seeded successfully")


if __name__ == "__main__":
    asyncio.run(init())
