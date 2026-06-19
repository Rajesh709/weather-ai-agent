import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

# Patch heavy dependencies before import
with patch("app.agent.weather_agent.ChatOpenAI"):
    with patch("app.memory.redis_memory.aioredis"):
        from app.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "Weather AI Agent" in response.json()["message"]


def test_health_endpoint():
    with patch("app.api.routes._memory_manager.ping", new_callable=AsyncMock, return_value=True):
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "redis" in data


def test_chat_empty_message():
    response = client.post("/api/v1/chat", json={"message": "  ", "session_id": "test"})
    assert response.status_code == 400


def test_chat_valid_message():
    mock_response = "It's 32°C and sunny in Hyderabad."
    with patch("app.api.routes.get_agent") as mock_get_agent:
        mock_agent = AsyncMock()
        mock_agent.chat.return_value = mock_response
        mock_get_agent.return_value = mock_agent

        response = client.post(
            "/api/v1/chat",
            json={"message": "What's the weather in Hyderabad?", "session_id": "test-session"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == "test-session"
