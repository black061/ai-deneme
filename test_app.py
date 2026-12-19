import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_home_serves_site():
    response = client.get("/")
    assert response.status_code == 200
    assert "Yanımda AI" in response.text


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_demo_chat_without_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    response = client.post("/api/chat", json={"message": "Merhaba", "character": "asya", "history": []})
    assert response.status_code == 200
    assert response.json()["mode"] == "demo"
    assert "Merhaba" in response.json()["reply"]


def test_rejects_invalid_character():
    response = client.post("/api/chat", json={"message": "Merhaba", "character": "unknown"})
    assert response.status_code == 422
