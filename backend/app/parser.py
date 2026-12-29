import hashlib
import itertools
import math
import os
import re
import unicodedata
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pymupdf
from docx import Document


class Invalid(ValueError):
    pass


HEADINGS = {
    "Summary": "summary|profile|objective|professional summary|about me|career objective",
    "Skills": (
        r"skills|technical skills|core competencies|technologies|key skills|expertise"
        r"|(?:technical )?skills\s*(?:&|and|/)\s*(?:tools|competencies|technologies)"
        r"|(?:technical )?skill set|technical expertise|technical proficiencies"
        r"|technical competencies|programming skills|programming languages|skills summary|technical proficiency|technical proficiencies|tools and technologies|skills and tools|skills & technologies"
    ),
    "Experience": "experience|work history|employment history|work experience|professional experience|internships?|employment",
    "Projects": "projects|personal projects|academic projects|selected projects|technical projects|project experience|key projects",
    "Education": "education|academic background|qualifications|educational qualifications",
    "Certifications": "certifications?|licenses|courses",
    "Achievements": "achievements|awards|accomplishments",
    "Languages": "languages",
}


TESSDATA = Path(__file__).resolve().parents[2] / ".local/tessdata"
ENGLISH = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"


def readable(text):
    return (
        len(re.findall(r"[a-zA-Z]{2,}", text)) >= 12
        and text.count("�") <= len(text) * 0.02
    )


def recognize(page):
    if os.getenv("SKILLLENS_HOSTED") == "1":
        raise Invalid("OCR unavailable. Export a text PDF.")
    try:
        with (TESSDATA / "eng.traineddata").open("rb") as model:
            if hashlib.file_digest(model, "sha256").hexdigest() != ENGLISH:
                raise Invalid("OCR English data failed validation. Export a text PDF.")
    except OSError as exc:
        raise Invalid("OCR English data unavailable. Export a text PDF.") from exc
    try:
        result = page.get_textpage_ocr(
            full=True, language="eng", dpi=150, tessdata=str(TESSDATA)
        )
        text = result.extractText()
    except (RuntimeError, ValueError, pymupdf.mupdf.FzErrorBase) as exc:
        raise Invalid("Local OCR engine failed. Export a text PDF.") from exc
    if not readable(text):
        raise Invalid(
            "OCR found too little readable English. Use a clearer scan or text PDF."
        )
    return text


def extract(raw, kind):
    warnings = []
    if kind == "pdf" and raw.startswith(b"%PDF-"):
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            if doc.needs_pass or doc.is_repaired or not 1 <= len(doc) <= 15:
                raise Invalid("Use an intact, unlocked PDF of 1–15 pages.")
            lines = []
            scans = []
            for page in doc:
                blocks = page.get_text("blocks", sort=True)
                rows = {}
                for word in page.get_text("words"):
                    rows.setdefault(round(word[1] / 3), []).append(word[:3])
                separated = False
                for row in rows.values():
                    row.sort()
                    if any(b[0] - a[2] > 36 for a, b in itertools.pairwise(row)):
                        separated = True
                        break
                if separated or any(
                    a[2] < b[0] and min(a[3], b[3]) > max(a[1], b[1])
                    for a in blocks[:100]
                    for b in blocks[:100]
                ):
                    warnings.append(
                        "Side-by-side text may read out of order. Check the preview and use one column."
                    )
                content = "\n".join(b[4] for b in blocks if b[6] == 0)
                if not readable(content) and (page.get_images() or not content.strip()):
                    width, height = (
                        math.ceil(v * 150 / 72)
                        for v in (page.rect.width, page.rect.height)
                    )
                    if max(width, height) > 3500 or width * height > 3_000_000:
                        raise Invalid(
                            "OCR page too large. Use A4 or Letter at normal scale."
                        )
                    scans.append(page.number)
                    if len(scans) > 3:
                        raise Invalid(
                            "OCR supports up to 3 scanned pages. Export a text PDF."
                        )
                lines.append(content)
                if sum(map(len, lines)) > 80000:
                    raise Invalid("Document text exceeds 80,000 characters.")
            for index in scans:
                lines[index] = recognize(doc[index])
            if scans:
                warnings.append(
                    "English OCR on pages "
                    + ", ".join(str(i + 1) for i in scans)
                    + ". Verify names, numbers and spelling in the preview."
                )
    elif kind == "docx" and raw.startswith(b"PK\x03\x04"):
        with ZipFile(BytesIO(raw)) as z:
            entries = z.infolist()
            if (
                len(entries) > 300
                or sum(e.file_size for e in entries) > 30_000_000
                or "word/document.xml" not in z.namelist()
                or any(e.flag_bits & 1 or e.filename.endswith(".bin") for e in entries)
            ):
                raise Invalid(
                    "Use a smaller standard DOCX without macros or encryption."
                )
            for e in entries:
                if (
                    e.filename.endswith((".xml", ".rels"))
                    and b"<!DOCTYPE" in z.read(e).upper()
                ):
                    raise Invalid("Unsupported XML declarations.")
        doc = Document(BytesIO(raw))
        lines = []
        for item in doc.iter_inner_content():
            if hasattr(item, "rows"):
                warnings.append(
                    "Table cells can disrupt reading order. Move key facts into plain paragraphs."
                )
                lines.extend(c.text for row in item.rows for c in row.cells)
            else:
                lines.append(item.text)
    else:
        raise Invalid("File contents must match PDF or DOCX.")
    text = "\n".join(lines).strip()
    if len(text) > 80000 or any(len(x) > 4000 for x in text.splitlines()):
        raise Invalid("Shorten the document or break up long lines.")
    if not readable(text):
        raise Invalid("Too little readable English text. Export a text-based document.")
    return text, sorted(set(warnings))


def sections(text):
    group = "Header"
    result = {group: []}
    for line in text.splitlines():
        line = (
            unicodedata.normalize("NFKC", line)
            .replace("\u00ad", "")
            .replace("\u200b", "")
            .strip(" \t\u2022\u2013\u2014-")
        )
        if not line:
            continue
        for key, names in HEADINGS.items():
            m = re.fullmatch(
                rf"(?:{names})\s*(?:(?::|\||[\u2013\u2014])\s*(.*))?",
                line,
                re.IGNORECASE,
            )
            if m:
                group, line = key, m[1] or ""
                break
        if line:
            result.setdefault(group, []).append(line)
    return {k: "\n".join(v) for k, v in result.items() if v}
