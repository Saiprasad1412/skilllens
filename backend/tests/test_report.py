import base64

import pymupdf

from backend.app.report import report
from backend.app.score import analyze


def inspect(payload):
    doc = pymupdf.open(stream=base64.b64decode(payload), filetype="pdf")
    pages = []
    for i, page in enumerate(doc):
        text = page.get_text()
        assert "SkillLens" in text and f"{i + 1} / {len(doc)}" in text
        for x0, y0, x1, y1, *_ in page.get_text("blocks"):
            assert 35 <= x0 <= x1 <= 562
            assert 8 <= y0 <= y1 <= 815
        pages.append(text)
    return doc, "\n".join(pages)


def test_structured_report():
    data = analyze(
        "Skills: Python, SQL, React\nProjects\nBuilt Python dashboards for clients.\nEducation\nBachelor",
        [],
        "Required: Python, SQL, React, Docker.",
    )
    doc, text = inspect(report(data))
    assert "Score breakdown" in doc[0].get_text()
    assert (
        text.index("Score breakdown")
        < text.index("Skills overview")
        < text.index("Recommended Improvements")
    )
    assert "Practical skill evidence" in text
    assert "Strengthen your skill evidence" in text
    assert "ADDITIONAL SUGGESTION | NOT SCORED" in text
    assert "Extracted resume text" not in text
    assert len(doc) < 7
    doc.close()


def test_multi_page_report_preserves_long_content():
    data = analyze(
        "Skills: Python, SQL\nProjects\nBuilt Python reports for users.\nEducation\nBachelor",
        [],
    )
    long = (
        "A very long recommendation with multiple actionable ideas. " * 130
        + "ENDMARKER"
    )
    row = data["categories"][0]
    row.update(action=long, priority="Critical", percent=50)
    doc, text = inspect(report(data))
    assert "ENDMARKER" in text and "(continued)" in text
    assert len(doc) > 2
    assert "Skills overview" in text and "Recommended Improvements" in text
    doc.close()
