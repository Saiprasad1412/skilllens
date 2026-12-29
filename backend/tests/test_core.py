import base64
from io import BytesIO
from pathlib import Path

import pymupdf
import pytest
from docx import Document
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.score import analyze, skills

client = TestClient(app)


def post(raw, kind="pdf", jd=b""):
    return client.post(
        "/api/v1/analyze/" + kind,
        content=jd + raw,
        headers={"X-Job-Bytes": str(len(jd))},
    )


@pytest.mark.parametrize("file", list(Path("data/sample-resumes").glob("*")))
def test_samples(file):
    response = post(file.read_bytes(), file.suffix[1:])
    assert response.status_code == 200, response.text[:300]
    r = response.json()
    assert r["skills"] and len(r["categories"]) == 7, r.get("detail")
    assert (
        "SkillLens"
        in pymupdf.open(stream=base64.b64decode(r["pdf"]), filetype="pdf")[0].get_text()
    )


def test_rate_limit(monkeypatch):
    # Exercise middleware without launching document workers.
    from types import SimpleNamespace

    from backend.app import main

    now = 100
    monkeypatch.setattr(main, "time", SimpleNamespace(monotonic=lambda: now))
    for _ in range(30):
        assert post(b"", "invalid").status_code == 422
    assert post(b"", "invalid").status_code == 429
    now += 61
    assert post(b"", "invalid").status_code == 422


def test_worker_timeout(monkeypatch):
    import asyncio
    from unittest.mock import Mock
    from uuid import uuid4

    from backend.app import progress

    # Expire only the reader deadline, leaving the upload timer untouched.
    timer = Mock(wraps=asyncio)
    timer.FIRST_COMPLETED = asyncio.FIRST_COMPLETED
    timer.timeout.side_effect = lambda seconds: asyncio.timeout(0)
    monkeypatch.setattr(progress, "asyncio", timer)
    token = str(uuid4())
    response = client.post(
        "/api/v1/analyze/docx",
        content=Path("data/sample-resumes/marketing.docx").read_bytes(),
        headers={"X-Progress-ID": token},
    )
    timer.timeout.assert_called_once_with(15)
    assert response.status_code == 422
    assert response.json() == {"detail": "Document took too long to read."}
    assert not any(key[1] == token for key in progress.active)


def test_match():
    raw = Path("data/sample-resumes/graduate.pdf").read_bytes()

    def run(name):
        return post(
            raw, jd=Path("data/sample-job-descriptions/" + name + ".txt").read_bytes()
        ).json()

    a = run("api")
    assert a["score"] == run("api")["score"] > run("hr")["score"]
    assert a["preferred"] == ["AWS", "Docker"]


@pytest.mark.parametrize("raw", [b"", b"%PDF-rubbish", b"PK\x03\x04", b"invalid"])
def test_bad(raw):
    assert post(raw, "docx" if raw.startswith(b"PK") else "pdf").status_code == 422


def test_empty():
    b = BytesIO()
    Document().save(b)
    assert post(b.getvalue(), "docx").status_code == 422
    pdf = pymupdf.open()
    pdf.new_page()
    assert post(pdf.tobytes()).status_code == 422


def test_rules():
    assert skills("JS React Native C++ C# ML Node Postgres") == {
        "JavaScript",
        "React Native",
        "C++",
        "C#",
        "Machine Learning",
        "Node.js",
        "PostgreSQL",
    }
    text = "Skills\nJS\nProjects\nBuilt JS for 25 users\nEducation\nBachelor"
    for job in ("", "Required: JS SQL Bachelor"):
        r = analyze(text, [], job)
        assert r["score"] == analyze(text.replace("JS", "JS " * 50), [], job)["score"]
        assert r["score"] == analyze("Someone Else\n" + text, [], job)["score"]
        assert r["score"] > analyze(text, ["table"], job)["score"]
