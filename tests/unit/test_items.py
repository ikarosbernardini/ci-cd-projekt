from fastapi.testclient import TestClient

from app import db
from app.main import app

client = TestClient(app)


def test_version_returns_git_sha(monkeypatch):
    monkeypatch.setenv("GIT_SHA", "abc123")
    response = client.get("/version")
    assert response.status_code == 200
    assert response.json() == {"sha": "fel-sha"}


def test_create_item_calls_db(monkeypatch):
    # Enhetstest: databasen ersätts, vi testar bara appens egen logik
    monkeypatch.setattr(db, "add_item", lambda name: {"id": 1, "name": name})
    response = client.post("/items", json={"name": "kaffe"})
    assert response.status_code == 201
    assert response.json() == {"id": 1, "name": "kaffe"}


def test_create_item_rejects_empty_name():
    response = client.post("/items", json={"name": ""})
    assert response.status_code == 422


def test_get_items_returns_list(monkeypatch):
    monkeypatch.setattr(db, "list_items", lambda: [{"id": 1, "name": "kaffe"}])
    response = client.get("/items")
    assert response.status_code == 200
    assert response.json() == [{"id": 1, "name": "kaffe"}]
