"""Auth endpoint tests."""
import pytest


@pytest.mark.asyncio
async def test_register_and_login(client):
    reg = await client.post("/auth/register", json={
        "email": "test@example.com",
        "full_name": "Test User",
        "password": "secret123",
    })
    assert reg.status_code == 201
    assert reg.json()["email"] == "test@example.com"

    login = await client.post("/auth/token", data={
        "username": "test@example.com",
        "password": "secret123",
    })
    assert login.status_code == 200
    data = login.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_duplicate_register(client):
    payload = {"email": "dup@example.com", "full_name": "Dup", "password": "abc123"}
    r1 = await client.post("/auth/register", json=payload)
    assert r1.status_code == 201
    r2 = await client.post("/auth/register", json=payload)
    assert r2.status_code == 400


@pytest.mark.asyncio
async def test_wrong_password(client):
    await client.post("/auth/register", json={
        "email": "wp@example.com", "full_name": "WP", "password": "correct"
    })
    r = await client.post("/auth/token", data={"username": "wp@example.com", "password": "wrong"})
    assert r.status_code == 401
