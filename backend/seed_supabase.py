"""Seed demo user directly into Supabase via REST API."""
import os
from pathlib import Path

import bcrypt
import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def main():
    if not SUPABASE_URL or not SERVICE_KEY:
        print("ERROR: Supabase credentials not found in .env")
        return

    hashed = hash_password("admin")
    print(f"Password hash generated: {hashed[:30]}...")

    headers = {
        "apikey": SERVICE_KEY,
        "Authorization": f"Bearer {SERVICE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }

    # First, ensure the users table exists by running the SQL setup
    # Check if user already exists
    r = httpx.get(
        f"{SUPABASE_URL}/rest/v1/users",
        headers=headers,
        params={"select": "id,email", "email": "eq.riccardo.gaetti@gmail.com"},
    )
    print(f"Check existing: {r.status_code} {r.text[:200]}")

    if r.status_code == 200 and r.json():
        print("User already exists!")
        return

    # Try to insert the user
    user_data = {
        "email": "riccardo.gaetti@gmail.com",
        "full_name": "Riccardo Gaetti",
        "hashed_password": hashed,
        "role": "admin",
        "is_active": True,
        "is_verified": True,
    }

    r = httpx.post(
        f"{SUPABASE_URL}/rest/v1/users",
        headers=headers,
        json=user_data,
    )
    print(f"Insert result: {r.status_code} {r.text[:300]}")

    if r.status_code == 201:
        print("\n[SUCCESS] Demo user created!")
        print(f"  Email: riccardo.gaetti@gmail.com")
        print(f"  Password: admin")
        print(f"  Role: admin")
    elif r.status_code == 404:
        print("\n[INFO] Table 'users' does not exist yet. Running SQL setup...")
        # Run the SQL setup file
        sql_file = Path(__file__).parent.parent / "infra" / "supabase_mip_setup.sql"
        if sql_file.exists():
            sql = sql_file.read_text()
            r2 = httpx.post(
                f"{SUPABASE_URL}/rest/v1/rpc/exec_sql",
                headers=headers,
                json={"query": sql},
            )
            print(f"SQL setup: {r2.status_code} {r2.text[:200]}")
        else:
            print(f"SQL file not found at {sql_file}")
    else:
        print(f"\n[ERROR] Could not create user: {r.text}")


if __name__ == "__main__":
    main()
