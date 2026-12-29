import os
from io import BytesIO
from pathlib import Path

from docx import Document
from fastapi.testclient import TestClient

from backend.app.accounts import engine
from backend.app.main import app, hosted, origin


def smoke():
    assert not os.getenv("DATABASE_URL")
    client = TestClient(app, base_url=origin if hosted else "http://testserver")
    if hosted:
        assert engine is None
        assert client.get("/api/v1/capabilities").json() == {"accounts": False}
        for path in ["/", "/privacy", "/jobs", "/graduate.pdf", "/healthz"]:
            r = client.get(path)
            print(path, r.status_code)
            assert r.status_code == 200 and "content-security-policy" in r.headers
        assert (
            client.get("/healthz", headers={"host": "evil.example"}).status_code == 400
        )
        assert client.get("/.local/appkey").status_code == 404
        assert client.post("/api/v1/register").status_code == 503
    sample = Path("frontend/public/graduate.pdf").read_bytes()
    pdf = client.post(
        "/api/v1/analyze/pdf",
        content=sample,
        headers={"origin": origin, "X-SkillLens": "guest"},
    )
    assert pdf.status_code == 200 and pdf.json()["pdf"], pdf.status_code
    doc = Document()
    doc.add_paragraph(
        "Synthetic Candidate\nSkills\nPython SQL Java\nExperience\nBuilt a reporting service for a team of engineers and tested the application with automated tests."
    )
    stream = BytesIO()
    doc.save(stream)
    path = "/api/v1/analyze/docx"
    assert (
        client.post(path, headers={"origin": "https://evil.example"}).status_code == 403
    )
    r = client.post(
        path,
        content=b"Python required" + stream.getvalue(),
        headers={"origin": origin, "X-Job-Bytes": "15", "X-SkillLens": "guest"},
    )
    print(hosted, r.status_code, r.json().get("detail"))
    assert r.status_code == 200 and r.json()["pdf"]
    if hosted:
        assert "Lexical" in r.json()["dutyHint"]


if __name__ == "__main__":
    smoke()
