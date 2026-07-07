"""Test direct asyncpg connection to Supabase."""
import asyncio
import os
from pathlib import Path

import asyncpg
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")


async def test_conn():
    try:
        conn = await asyncpg.connect(
            host="db.wyqesimzxieykmyhfvqs.supabase.co",
            port=5432,
            user="postgres",
            password="[MeetingAI]",
            database="postgres",
            ssl="require",
        )
        print("Connected successfully!")
        # Check if users table exists
        rows = await conn.fetch("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name")
        for r in rows:
            print(f"  Table: {r['table_name']}")
        await conn.close()
    except Exception as e:
        print(f"Connection failed: {e}")


if __name__ == "__main__":
    asyncio.run(test_conn())
