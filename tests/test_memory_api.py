from __future__ import annotations

from fastapi.testclient import TestClient


def test_memory_facts_crud(client: TestClient):
    # List facts (empty initially)
    resp = client.get("/api/memory/facts")
    assert resp.status_code == 200
    data = resp.json()
    assert "facts" in data
    assert "categories" in data

    # Create a fact
    resp = client.post("/api/memory/facts", json={"category": "personal", "key": "test_key", "value": "test_value", "confidence": 1.0})
    assert resp.status_code == 200
    fact = resp.json()
    assert fact["key"] == "test_key"
    assert fact["value"] == "test_value"
    fact_id = fact["id"]

    # Update the fact
    resp = client.patch(f"/api/memory/facts/{fact_id}", json={"value": "updated_value"})
    assert resp.status_code == 200
    assert resp.json()["value"] == "updated_value"

    # Delete the fact
    resp = client.delete(f"/api/memory/facts/{fact_id}")
    assert resp.status_code == 200
    assert resp.json()["deleted"] is True


def test_memory_tasks_crud(client: TestClient):
    resp = client.get("/api/memory/tasks")
    assert resp.status_code == 200
    data = resp.json()
    assert "tasks" in data

    resp = client.post("/api/memory/tasks", json={"title": "Test task", "priority": "high"})
    assert resp.status_code == 200
    task = resp.json()
    assert task["title"] == "Test task"
    task_id = task["id"]

    resp = client.patch(f"/api/memory/tasks/{task_id}", json={"status": "done"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"

    resp = client.delete(f"/api/memory/tasks/{task_id}")
    assert resp.status_code == 200


def test_memory_events_crud(client: TestClient):
    resp = client.get("/api/memory/events")
    assert resp.status_code == 200

    resp = client.post("/api/memory/events", json={
        "title": "Test event", "start_time": "2026-06-01T10:00:00",
    })
    assert resp.status_code == 200
    event = resp.json()
    assert event["title"] == "Test event"
    event_id = event["id"]

    resp = client.delete(f"/api/memory/events/{event_id}")
    assert resp.status_code == 200


def test_memory_preferences_crud(client: TestClient):
    resp = client.get("/api/memory/preferences")
    assert resp.status_code == 200

    resp = client.post("/api/memory/preferences", json={"domain": "chat", "key": "language", "value": "Arabic"})
    assert resp.status_code == 200
    pref = resp.json()
    assert pref["key"] == "language"
    pref_id = pref["id"]

    resp = client.delete(f"/api/memory/preferences/{pref_id}")
    assert resp.status_code == 200


def test_memory_stats(client: TestClient):
    resp = client.get("/api/memory/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_messages" in data
    assert "total_facts" in data
    assert "total_tasks" in data
    assert "total_events" in data


def test_memory_search(client: TestClient):
    resp = client.get("/api/memory/search", params={"q": "test", "limit": 5})
    assert resp.status_code == 200
    data = resp.json()
    assert "results" in data


def test_memory_export(client: TestClient):
    resp = client.post("/api/memory/export")
    assert resp.status_code == 200
    data = resp.json()
    assert "exported_at" in data
    assert "facts" in data
    assert "tasks" in data
    assert "events" in data
    assert "preferences" in data


def test_memory_purge(client: TestClient):
    resp = client.delete("/api/memory/purge")
    assert resp.status_code == 200
    data = resp.json()
    assert data["purged"] is True
