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
        data = {"email": f"{uuid4()}@example.test", "password": str(uuid4())}
        assert client.post("/api/v1/register", json=data).status_code == 200
        assert client.post("/api/v1/login", json=data).status_code == 200
    try:
        from backend.app.accounts import cookie, digest
        from backend.app.progress import active, labels

        token = str(uuid4())
        key = (digest(a.cookies[cookie]), token)
        active[key] = labels["parse"]
        try:
            path = "/api/v1/progress/" + token
            assert a.get(path).json() == {"stage": labels["parse"]}
            assert b.get(path).json() == {"stage": None}
            assert TestClient(app).get(path).json() == {"stage": None}
        finally:
            active.pop(key)
        assert (
            a.post(
                "/api/v1/analyze/pdf",
                headers={"X-SkillLens": "save", "X-Job-Bytes": "12"},
                content=b"Python & SQL"
                + Path("data/sample-resumes/graduate.pdf").read_bytes(),
            ).status_code
            == 200
        )
        item = a.get("/api/v1/history").json()[0]
        assert "text" not in item["findings"]
        assert b.get("/api/v1/history").json() == []
        path = "/api/v1/history/" + str(item["id"])
        assert a.get(path + "/job").json() == {"job": "Python & SQL"}
        assert b.get(path + "/job").status_code == 404
        assert b.delete(path).status_code == 404
        other = TestClient(app)
        other.headers["X-SkillLens"] = "1"
        assert other.post("/api/v1/login", json=data).status_code == 200
        replacement = str(uuid4())
        change = {"current_password": str(uuid4()), "new_password": replacement}
        assert b.post("/api/v1/password", json=change).status_code == 403
        change["current_password"] = data["password"]
        assert b.post("/api/v1/password", json=change).status_code == 200
        assert b.get("/api/v1/me").status_code == 401
        assert other.get("/api/v1/me").status_code == 401
        assert b.post("/api/v1/login", json=data).status_code == 401
        data["password"] = replacement
        assert b.post("/api/v1/login", json=data).status_code == 200
        assert a.delete(path).status_code == 200
        assert a.get("/api/v1/history").json() == []
    finally:
        for client in [a, b]:
            assert client.delete("/api/v1/me").status_code == 200
            assert client.get("/api/v1/me").status_code == 401
