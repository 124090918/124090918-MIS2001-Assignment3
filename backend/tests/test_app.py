"""API tests. No database server is needed because a fake store is injected."""

import pytest

from app import create_app
from store import InMemoryTaskStore


@pytest.fixture()
def client():
    store = InMemoryTaskStore(
        [
            {"title": "Write API tests", "status": "done", "priority": "high"},
            {"title": "Containerize services", "status": "todo", "priority": "medium"},
        ]
    )
    app = create_app(store=store, serve_frontend=False)
    app.config.update(TESTING=True)
    return app.test_client()


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_list_tasks(client):
    response = client.get("/api/tasks")
    assert response.status_code == 200
    assert len(response.get_json()) == 2


def test_create_task(client):
    response = client.post(
        "/api/tasks",
        json={"title": "Deploy app", "description": "Use GitHub Actions", "priority": "high"},
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["id"] == 3
    assert body["status"] == "todo"
    assert body["priority"] == "high"
    assert len(client.get("/api/tasks").get_json()) == 3


def test_create_task_rejects_empty_title(client):
    response = client.post("/api/tasks", json={"title": "   "})
    assert response.status_code == 400
    assert "title" in response.get_json()["error"]


def test_create_task_rejects_unknown_field(client):
    response = client.post("/api/tasks", json={"title": "A task", "unknown": 1})
    assert response.status_code == 400


def test_get_task_and_missing_task(client):
    assert client.get("/api/tasks/1").get_json()["title"] == "Write API tests"
    assert client.get("/api/tasks/999").status_code == 404


def test_update_task(client):
    response = client.patch("/api/tasks/2", json={"status": "done"})
    assert response.status_code == 200
    assert response.get_json()["status"] == "done"
    assert client.patch("/api/tasks/2", json={"status": "invalid"}).status_code == 400
    assert client.patch("/api/tasks/999", json={"status": "done"}).status_code == 404


def test_delete_task(client):
    assert client.delete("/api/tasks/1").status_code == 204
    assert client.get("/api/tasks/1").status_code == 404
    assert client.delete("/api/tasks/1").status_code == 404


def test_stats(client):
    assert client.get("/api/stats").get_json() == {
        "total": 2,
        "todo": 1,
        "in_progress": 0,
        "done": 1,
    }
