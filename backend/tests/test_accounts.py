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
        assert item["version_id"] is None
        assert "text" not in item["findings"]
        assert set(item["findings"]["skillEvidence"]) == {"examples", "mentionedOnly"}
        assert b.get("/api/v1/history").json() == []
        path = "/api/v1/history/" + str(item["id"])
        assert a.get(path + "/job").json() == {"job": "Python & SQL"}
        assert b.get(path + "/job").status_code == 404
        jobs = "/api/v1/jobs"
        draft = {"title": "Engineer", "job": "Python & SQL"}
        assert TestClient(app).get(jobs).status_code == 401
        assert a.post(jobs, json={**draft, "job": " "}).status_code == 422
        created = a.post(jobs, json=draft).json()
        url = f"{jobs}/{created['id']}"
        assert a.get(jobs).json()[0]["version"] == 1
        assert b.get(jobs).json() == []
        update = {**draft, "version": 1, "job": "Rust" * 1500}
        assert b.get(url).status_code == 404
        assert b.post(url, json=update).status_code == 404
        assert b.delete(url).status_code == 404
        assert a.post(url, json=update).json()["version"] == 2
        assert a.post(url, json=update).status_code == 409
        assert a.get(url).json()["job"] == update["job"]
        assert a.get(url + "?version=1").json()["job"] == draft["job"]
        assert b.get(url + "?version=1").status_code == 404
        assert a.delete(url).status_code == 200
        assert a.get(url + "?version=1").status_code == 404
        assert a.get(path + "/job").json() == {"job": draft["job"]}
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


@pytest.mark.skipif(engine is None, reason="local database not configured")
def test_version_privacy_and_search():
    base = "/api/v1/"
    history, resumes = base + "history", base + "resumes"
    clients = []
    try:
        for _ in range(2):
            client = TestClient(app, headers={"X-SkillLens": "1"})
            data = {"email": f"{uuid4()}@example.test", "password": str(uuid4())}
            assert client.post(base + "register", json=data).is_success
            assert client.post(base + "login", json=data).is_success
            clients.append(client)
        a, b = clients
        assert a.post(base + "me", json={"display_name": " Alex "}).is_success
        assert b.get(base + "me").json()["display_name"] == ""
        assert (
            TestClient(app, headers={"X-SkillLens": "1"}).delete(history).status_code
            == 401
        )

        def upload(client, file="graduate", job=b"Python", mode="save"):
            result = client.post(
                base + "analyze/pdf",
                content=job + Path(f"data/sample-resumes/{file}.pdf").read_bytes(),
                headers={
                    "X-SkillLens": mode,
                    "X-Resume-Name": "Data%20team",
                    "X-Job-Bytes": str(len(job)),
                },
            )
            assert result.is_success, result.status_code

        upload(a, mode="guest")
        assert a.get(history).json() == a.get(resumes).json() == []
        upload(a)
        upload(a, "developer")
        upload(a, job=b"SQL")
        rows = a.get(history).json()
        assert [r["resume_version"] for r in rows] == [1, 2, 1]
        assert rows[0]["version_id"] == rows[2]["version_id"]
        assert not {"text", "pdf", "sections", "details"} & rows[0]["findings"].keys()
        assert b.get(resumes).json() == []
        upload(b)
        other = b.get(history).json()
        assert other[0]["version_id"] != rows[0]["version_id"]
        series = resumes + "/" + str(a.get(resumes).json()[0]["id"])
        assert b.delete(series).status_code == 404
        path = history + "/" + str(rows[0]["id"])
        rename = {"label": "100%_Applied"}
        assert b.post(path, json=rename).status_code == 404
        assert a.post(path, json={"label": " "}).status_code == 422
        assert a.post(path, json=rename).is_success
        assert a.get(history, params={"q": "%_applied"}).json() == [
            {**rows[0], **rename}
        ]
        assert b.get(history, params={"q": "Applied"}).json() == []
        assert (
            a.get(
                history, params={"q": "data team", "limit": 1, "before": rows[0]["id"]}
            ).json()
            == rows[1:2]
        )
        assert a.get(history, params={"q": "python"}).json() == rows[1:]
        assert a.delete(series).is_success
        for old, new in zip(rows, a.get(history).json(), strict=True):
            assert new["version_id"] is None
            assert (old["findings"], old["job"]) == (new["findings"], new["job"])
        assert a.post(base + "jobs", json={"title": "Test", "job": "Python"}).is_success
        upload(a)
        assert a.delete(history).is_success
        assert a.get(history).json() == a.get(resumes).json() == []
        assert a.get(base + "me").json()["display_name"] == "Alex"
        job_id = a.get(base + "jobs").json()[0]["id"]
        assert a.get(f"{base}jobs/{job_id}").json()["job"] == "Python"
        assert b.get(history).json() == other
    finally:
        for client in clients:
            assert client.delete(base + "me").is_success
