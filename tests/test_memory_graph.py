import uuid

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _auth_headers():
    username = f"graph_{uuid.uuid4().hex[:8]}"
    reg = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "display_name": "Graph User",
            "password": "testpass123",
        },
    )
    token = reg.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_memory_graph_branches_and_links():
    headers = _auth_headers()

    root = client.post(
        "/api/ai/graph/nodes",
        headers=headers,
        json={
            "title": "Проект Lewis",
            "memory": "Главный проект",
            "category": "project",
        },
    )
    assert root.status_code == 200
    root_id = root.json()["id"]

    child = client.post(
        "/api/ai/graph/nodes",
        headers=headers,
        json={
            "title": "Архитектура",
            "memory": "Связано с [[Проект Lewis]]",
            "category": "fact",
            "parent_id": root_id,
        },
    )
    assert child.status_code == 200
    child_id = child.json()["id"]

    graph = client.get("/api/ai/graph", headers=headers)
    assert graph.status_code == 200
    data = graph.json()
    assert len(data["nodes"]) >= 2
    assert any(e["relation"] in ("branch", "wiki") for e in data["edges"])

    link = client.post(
        "/api/ai/graph/links",
        headers=headers,
        json={"source_id": root_id, "target_id": child_id, "relation": "related"},
    )
    assert link.status_code == 200

    layout = client.post("/api/ai/graph/layout", headers=headers)
    assert layout.status_code == 200
    assert layout.json()["nodes"][0]["canvas_x"] != 0

    deleted = client.delete(f"/api/ai/graph/nodes/{child_id}", headers=headers)
    assert deleted.status_code == 200


def test_wiki_links_parser():
    from app.services.wiki_links import parse_wiki_targets

    assert parse_wiki_targets("См. [[Проект]] и [[42]]") == ["Проект", "42"]
