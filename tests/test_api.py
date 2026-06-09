import uuid

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "online"
    assert data["name"] == "Lewis"
    assert data["version"] == "0.3.0"


def test_legacy_chat_disabled():
    r = client.post("/chat", json={"message": "hello"})
    assert r.status_code == 410


def test_login_admin():
    r = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    assert data["user"]["role"] == "admin"


def test_register_and_me():
    username = f"pytest_{uuid.uuid4().hex[:8]}"
    r = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": "Pytest User",
            "password": "testpass123",
        },
    )
    assert r.status_code == 200
    token = r.json()["access_token"]

    me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["username"] == username


def test_admin_stats_requires_auth():
    r = client.get("/api/admin/stats")
    assert r.status_code == 401

    login = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = login.json()["access_token"]
    stats = client.get(
        "/api/admin/stats",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert stats.status_code == 200
    assert "users" in stats.json()


def test_pages_load():
    for path in ["/", "/login", "/messenger", "/ai", "/admin"]:
        r = client.get(path)
        assert r.status_code == 200
        assert "text/html" in r.headers["content-type"]


def test_direct_chat():
    username = f"chat_{uuid.uuid4().hex[:8]}"
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": "Chat Partner",
            "password": "testpass123",
        },
    )
    assert reg.status_code == 200

    admin = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = admin.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    room = client.post(
        "/api/messenger/rooms/direct",
        headers=headers,
        json={"username": username},
    )
    assert room.status_code == 200
    data = room.json()
    assert len(data["members"]) == 2

    again = client.post(
        "/api/messenger/rooms/direct",
        headers=headers,
        json={"username": username},
    )
    assert again.status_code == 200
    assert again.json()["id"] == data["id"]

    self_chat = client.post(
        "/api/messenger/rooms/direct",
        headers=headers,
        json={"username": "admin"},
    )
    assert self_chat.status_code == 400


def test_user_memories_crud():
    username = f"mem_{uuid.uuid4().hex[:8]}"
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": "Memory User",
            "password": "testpass123",
        },
    )
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post(
        "/api/ai/memories",
        headers=headers,
        json={"memory": "Любит кофе", "category": "preference"},
    )
    assert created.status_code == 200
    mem_id = created.json()["id"]

    listed = client.get("/api/ai/memories", headers=headers)
    assert listed.status_code == 200
    assert any(m["id"] == mem_id for m in listed.json())

    updated = client.patch(
        f"/api/ai/memories/{mem_id}",
        headers=headers,
        json={"memory": "Любит эспрессо"},
    )
    assert updated.status_code == 200
    assert updated.json()["memory"] == "Любит эспрессо"

    deleted = client.delete(f"/api/ai/memories/{mem_id}", headers=headers)
    assert deleted.status_code == 200
