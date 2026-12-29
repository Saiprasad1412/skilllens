from collections import deque
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.app import recovery
from backend.app.accounts import digest, engine
from backend.app.main import app


@pytest.mark.skipif(engine is None, reason="requires PostgreSQL")
def test_recovery(monkeypatch, tmp_path):
    monkeypatch.setattr(recovery, "mailbox", tmp_path)
    monkeypatch.setattr(recovery, "attempts", deque())
    monkeypatch.delenv("SKILLLENS_DEV_RECOVERY", raising=False)
    a, b = [TestClient(app, headers={"X-SkillLens": "1"}) for _ in range(2)]
    api = "/api/v1/"
    email = f"{uuid4()}@example.test"
    original = {"email": email, "password": str(uuid4())}
    new = {"email": email, "password": str(uuid4())}

    def issue(address=email):
        return a.post(api + "recovery/request", json={"email": address})

    def reset(token):
        return a.post(
            api + "recovery/reset", json={"token": token, "password": new["password"]}
        )

    assert issue().status_code == 404
    monkeypatch.setenv("SKILLLENS_DEV_RECOVERY", "1")
    assert a.post(api + "register", json=original).is_success
    try:
        for client in (a, b):
            assert client.post(api + "login", json=original).is_success
        assert issue(str(uuid4()) + "@example.test").json() == {"accepted": True}
        assert not list(tmp_path.iterdir())
        assert issue().json() == {"accepted": True}
        path = tmp_path / digest(email)
        first = path.read_text()
        assert issue().is_success
        assert reset(first).status_code == 400
        with engine.begin() as c:
            stored = c.execute(
                text(
                    "update users set reset_until=now() where email=:e returning reset_digest"
                ),
                {"e": email},
            ).scalar_one()
            assert stored == digest(path.read_text())
        assert reset(path.read_text()).status_code == 400
        assert issue().is_success
        assert issue().status_code == 429
        token = path.read_text()
        assert reset(token).is_success
        assert reset(token).status_code == 400
        assert b.get(api + "me").status_code == 401
        assert a.post(api + "login", json=original).status_code == 401
        assert a.post(api + "login", json=new).is_success
        for _ in range(6):
            assert reset("bad").status_code == 400
        assert reset("bad").status_code == 429
    finally:
        with engine.begin() as c:
            c.execute(text("delete from users where email=:e"), {"e": email})
