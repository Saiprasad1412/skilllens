from io import BytesIO

import pymupdf
import pytest
from docx import Document

from backend.app.details import details
from backend.app.parser import Invalid, extract
from backend.app.score import analyze, skills
from backend.tests.test_core import post


def test_distinct():
    assert skills("Java C React") == {"Java", "C", "React"}
    assert skills("React Native, React.js, C++, JavaScript") == {
        "React Native",
        "React",
        "C++",
        "JavaScript",
    }
    assert skills("NLP AI ML JS Postgres Node") == skills(
        "Natural language processing artificial intelligence machine learning javascript PostgreSQL Node.js"
    )


def test_checks():
    text = "Skills: SQL, Python, React\nInternships\nBuilt SQL reports for 25 users\nEducation\nBachelor"
    base = analyze(text, [])

    def values(t, j=""):
        return {c["name"]: c["percent"] for c in analyze(t, [], j)["categories"]}

    rows = values(text)
    assert (
        rows["Impact"]
        == rows["Skills"]
        == rows["Readability"]
        == rows["Completeness"]
        == 100
    )
    assert (
        rows["Contact"] == 0
        and values("a@example.test 2025550111\n" + text)["Contact"] == 100
    )
    assert values("Summary\nOnly a profile here")["Completeness"] == 0
    job = values(text, "Required: SQL, Bachelor\nPreferred: Docker")
    assert (
        job["Education"] == 100
        and job["Skill match"] == 75
        and job["Relevant work"] == 50
    )
    assert "Grammar" not in base["excluded"]
    assert values("Projects\nPython SQL React " * 5)["Work samples"] == 0
    assert values("Projects\nPython SQL React", "SQL")["Relevant work"] == 0
    assert details(base["sections"], text)["Degree line"] == "Bachelor"


def test_columns_and_password():
    doc = pymupdf.open()
    p = doc.new_page()
    for x in (30, 300):
        p.insert_text((x, 80), "Built clear reports in Python for ten clients")
    assert extract(doc.tobytes(), "pdf")[1]
    with pytest.raises(Invalid):
        extract(
            doc.tobytes(
                encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="test"
            ),
            "pdf",
        )


def test_table():
    d = Document()
    d.add_table(rows=1, cols=1).cell(
        0, 0
    ).text = "Built clear reports in Python for ten clients to track their daily sales figures"
    b = BytesIO()
    d.save(b)
    assert extract(b.getvalue(), "docx")[1]


def test_limits():
    assert post(b"x" * 10485761).status_code == 413


def test_inline_requirements():
    from backend.app.score import requirements

    for job in [
        "Required: SQL, Python Preferred: Docker",
        "SQL and Python required, Docker preferred",
    ]:
        assert requirements(job) == ({"SQL", "Python"}, {"Docker"})


def test_origin_and_csrf():
    from backend.tests.test_core import client

    assert client.post("/api/v1/register", json={}).status_code == 403
    assert (
        client.post(
            "/api/v1/analyze/pdf", headers={"origin": "https://example.test"}
        ).status_code
        == 403
    )


def test_image_only():
    doc = pymupdf.open()
    p = doc.new_page()
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 100, 100), False)
    pix.clear_with(180)
    p.insert_image(p.rect, pixmap=pix)
    with pytest.raises(Invalid, match="OCR"):
        extract(doc.tobytes(), "pdf")


def test_progress_cleanup():
    import asyncio

    from backend.app.progress import active, labels, watch

    async def scenario():
        reader = asyncio.StreamReader()
        reader.feed_data(b"extract\nprivate noise\n")
        reader.feed_eof()
        await watch(reader, "test")
        assert active.pop("test") == labels["extract"]

    asyncio.run(scenario())


def scan():
    with pymupdf.open() as source, pymupdf.open() as target:
        page = source.new_page()
        page.insert_text(
            (50, 90),
            "Skills\nPython and Docker\nExperience\nBuilt reliable reports for twenty clients using Python\nImproved customer service and reduced waiting times\nEducation\nBachelor of Science",
            fontsize=16,
        )
        raster = page.get_pixmap(dpi=150)
        out = target.new_page()
        out.insert_image(out.rect, pixmap=raster)
        assert not out.get_text()
        return target.tobytes(deflate=True)


def test_scan_worker():
    from backend.app.parser import TESSDATA

    if not (TESSDATA / "eng.traineddata").exists():
        pytest.skip("Install local English OCR data")
    response = post(scan())
    assert response.status_code == 200, response.text[:200]
    result = response.json()
    assert "Python" in result["skills"]
    assert "English OCR" in result["categories"][0]["evidence"]


def test_scan_limits(monkeypatch, tmp_path):
    monkeypatch.setattr("backend.app.parser.TESSDATA", tmp_path)
    with pytest.raises(Invalid, match="unavailable"):
        extract(scan(), "pdf")
    (tmp_path / "eng.traineddata").write_bytes(b"bad")
    with pytest.raises(Invalid, match="validation"):
        extract(scan(), "pdf")
    with pymupdf.open() as doc:
        for _ in range(4):
            doc.new_page()
        with pytest.raises(Invalid, match="3 scanned"):
            extract(doc.tobytes(), "pdf")
    with pymupdf.open() as doc:
        doc.new_page(width=2000, height=2000)
        with pytest.raises(Invalid, match="too large"):
            extract(doc.tobytes(), "pdf")


def test_language_evidence():
    jd = "Build Python dashboards and automate reports"
    line = "Built Python dashboards and automated reports for clients."
    text = "Projects\n" + line

    def review(value):
        return analyze(value, [], jd)

    result = review(text)
    assert result == review(text)
    assert result["version"] == "1.5"
    assert "Semantic relevance" in result["excluded"]
    assert "Grammar" in review("Skills\nPython")["excluded"]

    def evidence(value):
        return {row["name"]: row for row in review(value)["categories"]}

    assert "2/2" in evidence(text)["Relevant work"]["evidence"]
    unrelated = "Projects\nManaged retail teams for clients."
    assert "0/2" in evidence(unrelated)["Relevant work"]["evidence"]
    assert result["score"] > review(unrelated)["score"]
    assert result["score"] == review(text + ("\n" + line) * 20)["score"]
    bad = evidence(text + "\nWe was responsible for the the team.")["Grammar"]
    assert bad["percent"] == 50
    assert "were" in bad["evidence"] and "the the" in bad["evidence"]
    assert evidence(text + "\nI recieved a report.")["Grammar"]["percent"] == 75


@pytest.mark.parametrize(
    "heading",
    [
        "TECHNICAL SKILLS & TOOLS",
        "Technical Skills and Tools",
        "Skills / Technologies",
        "Technical Proficiencies",
        "Skill Set",
        "Technical Expertise",
    ],
)
def test_recognized_skills_score_and_section_heading(heading):
    text = (
        "Summary\nFictional graduate with practical programming experience.\n"
        + heading
        + "\nPython, SQL, React\n"
        "Projects\nBuilt reports for twenty users.\nEducation\nBachelor"
    )
    result = analyze(text, [])
    rows = {row["name"]: row for row in result["categories"]}
    assert result["skills"] == ["Python", "React", "SQL"]
    assert "Skills" in result["sections"]
    assert rows["Skills"]["percent"] == rows["Completeness"]["percent"] == 100
    assert not rows["Skills"]["action"]
    assert "3 distinct recognized skills detected" in rows["Skills"]["evidence"]


def test_skills_outside_dedicated_section_and_alias_deduplication():
    text = (
        "Summary\nGraduate familiar with Python and SQL.\n"
        "Projects\nBuilt React dashboards for twenty users.\nEducation\nBachelor"
    )
    result = analyze(text, [])
    rows = {row["name"]: row for row in result["categories"]}
    assert len(result["skills"]) == 3
    assert "Skills" not in result["sections"]
    assert rows["Skills"]["percent"] == 100 and not rows["Skills"]["action"]
    assert rows["Completeness"]["percent"] == 66.67
    assert "Missing: Skills" in rows["Completeness"]["evidence"]
    one = analyze("Summary\nJS, JavaScript, JS", [])
    assert one["skills"] == ["JavaScript"]
    score = next(row for row in one["categories"] if row["name"] == "Skills")
    assert score["percent"] == 33.33 and "1 distinct" in score["evidence"]
    none = analyze("Summary\nFictional learner building useful products.", [])
    assert not none["skills"]
    assert (
        next(row for row in none["categories"] if row["name"] == "Skills")["percent"]
        == 0
    )
    header = analyze("Python SQL React\nSummary\nFictional learner.", [])
    assert not header["skills"]  # The identity/header exclusion remains intact.


@pytest.mark.parametrize("kind", ["pdf", "docx"])
def test_skills_heading_through_real_upload(kind):
    lines = [
        "Fictional Graduate",
        "Summary",
        "A learner with practical programming experience building useful applications.",
        "TECHNICAL SKILLS & TOOLS",
        "Python, SQL, React",
        "Projects",
        "Built reports for twenty users using Python and tested results.",
        "Education",
        "Bachelor of Science",
    ]
    if kind == "pdf":
        with pymupdf.open() as doc:
            page = doc.new_page()
            for i, line in enumerate(lines):
                page.insert_text((50, 60 + 22 * i), line, fontsize=12)
            payload = doc.tobytes()
    else:
        doc = Document()
        for line in lines:
            doc.add_paragraph(line)
        buffer = BytesIO()
        doc.save(buffer)
        payload = buffer.getvalue()
    response = post(payload, kind)
    assert response.status_code == 200, response.text[:300]
    r = response.json()
    row = next(row for row in r["categories"] if row["name"] == "Skills")
    assert r["skills"] == ["Python", "React", "SQL"]
    assert r["version"] == "1.5"
    assert row["percent"] == 100 and not row["action"]
    assert "Skills" in r["sections"]


def test_action_skill_evidence_and_negations():
    result = analyze(
        "TECHNICAL PROFICIENCY | Python, SQL, Docker\n"
        "PROJECT EXPERIENCE\nBuilt Python dashboards for clients without Docker.\n"
        "SQL: familiarity only.\nNever used Kubernetes.\n"
        "Education: Bachelor",
        [],
        "Required: Python, SQL, Kubernetes. Docker preferred.",
    )
    assert result["skills"] == ["Docker", "Python", "SQL"]
    assert result["skillEvidence"] == {
        "examples": {"Python": ["Projects"]},
        "mentionedOnly": ["Docker", "SQL"],
    }
    assert result["required"] == ["Kubernetes"]
    assert result["preferred"] == []
    rows = {row["name"]: row for row in result["categories"]}
    assert rows["Relevant work"]["percent"] == 25
    assert "SQL" in rows["Relevant work"]["action"]
    assert "Kubernetes" in rows["Skill match"]["action"]


def test_claims_remain_distinct_from_proficiency():
    result = analyze(
        "Skills: Python, JavaScript, React\nProjects\nCurrently learning JavaScript.\nBuilt Python service for zero downtime.\nPython, JavaScript, React",
        [],
    )
    assert result["skillEvidence"]["examples"] == {"Python": ["Projects"]}
    assert result["skillEvidence"]["mentionedOnly"] == ["JavaScript", "React"]
    assert (
        next(x for x in result["categories"] if x["name"] == "Skills")["percent"] == 100
    )


def test_nonbreaking_heading_and_negated_requirement():
    from backend.app.parser import sections
    from backend.app.score import requirements

    assert (
        sections("Technical\u00a0proficiency\u2014Python, SQL")["Skills"]
        == "Python, SQL"
    )
    assert requirements("Required: SQL. Docker not required. Preferred: React") == (
        {"SQL"},
        {"React"},
    )
    assert not analyze("Summary\nNo experience with Python.", [])["skills"]
