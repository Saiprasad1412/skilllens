from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.accounts import engine
from backend.app.main import app


@pytest.mark.skipif(engine is None, reason="local database not configured")
def test_ownership():
    a, b = TestClient(app), TestClient(app)
    for client in [a, b]:
        client.headers["X-SkillLens"] = "1"
        data = dict(email=f"{uuid4()}@example.test", password=str(uuid4()))
        assert client.post("/api/v1/register", json=data).status_code == 200
        assert client.post("/api/v1/login", json=data).status_code == 200
    try:
        assert (
            a.post(
                "/api/v1/analyze/pdf",
                headers={"X-SkillLens": "save"},
                content=Path("data/sample-resumes/graduate.pdf").read_bytes(),
            ).status_code
            == 200
        )
        item = a.get("/api/v1/history").json()[0]
        assert "text" not in item["findings"]
        assert b.get("/api/v1/history").json() == []
        path = "/api/v1/history/" + str(item["id"])
        assert b.delete(path).status_code == 404
        assert a.delete(path).status_code == 200
        assert a.get("/api/v1/history").json() == []
    finally:
        for client in [a, b]:
            assert client.delete("/api/v1/me").status_code == 200
            assert client.get("/api/v1/me").status_code == 401
