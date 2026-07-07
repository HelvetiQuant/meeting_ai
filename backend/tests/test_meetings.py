"""Meeting CRUD tests."""
import pytest
from mip.core.security import create_access_token


def _auth_headers(org_id: str = "00000000-0000-0000-0000-000000000001") -> dict:
    token = create_access_token(
        subject="00000000-0000-0000-0000-000000000099",
        extra={"role": "admin", "org_id": org_id},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_create_meeting(client):
    r = await client.post(
        "/meetings",
        json={"title": "Q2 Review", "type": "project", "language": "en"},
        headers=_auth_headers(),
    )
    assert r.status_code == 201
    data = r.json()
    assert data["title"] == "Q2 Review"
    assert data["type"] == "project"
    assert data["status"] == "created"


@pytest.mark.asyncio
async def test_list_meetings(client):
    headers = _auth_headers()
    await client.post("/meetings", json={"title": "M1"}, headers=headers)
    await client.post("/meetings", json={"title": "M2"}, headers=headers)
    r = await client.get("/meetings", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) >= 2


@pytest.mark.asyncio
async def test_get_meeting_not_found(client):
    r = await client.get(
        "/meetings/00000000-0000-0000-0000-000000000000",
        headers=_auth_headers(),
    )
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_update_meeting(client):
    headers = _auth_headers()
    r = await client.post("/meetings", json={"title": "Old Title"}, headers=headers)
    mid = r.json()["id"]
    u = await client.patch(f"/meetings/{mid}", json={"title": "New Title"}, headers=headers)
    assert u.status_code == 200
    assert u.json()["title"] == "New Title"
