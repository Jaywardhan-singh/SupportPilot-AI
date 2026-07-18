from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import get_settings


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_login_and_chat_heuristic(client):
    settings = get_settings()
    login = client.post(
        "/api/auth/login",
        json={"email": settings.demo_admin_email, "password": settings.demo_admin_password},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    chat = client.post(
        "/api/chat",
        headers=headers,
        json={
            "message": "API returns 500 on /v1/orders",
            "tone": "technical",
            "generate_ticket": True,
            "generate_rca": True,
        },
    )
    assert chat.status_code == 200
    body = chat.json()
    assert body["conversation_id"]
    assert "issue_summary" in body
    assert isinstance(body["agent_trace"], list)


def test_upload_log(client, tmp_path):
    settings = get_settings()
    login = client.post(
        "/api/auth/login",
        json={"email": settings.demo_admin_email, "password": settings.demo_admin_password},
    )
    token = login.json()["access_token"]
    sample = Path(__file__).resolve().parents[2] / "docs" / "sample-logs" / "checkout-timeout.log"
    files = {"file": ("checkout-timeout.log", sample.read_bytes(), "text/plain")}
    res = client.post(
        "/api/upload",
        headers={"Authorization": f"Bearer {token}"},
        files=files,
        data={"category": "log"},
    )
    assert res.status_code == 200
    assert res.json()["id"]
