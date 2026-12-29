import itertools
import re
from io import BytesIO
from zipfile import ZipFile

import pymupdf
from docx import Document


class Invalid(ValueError):
    pass


HEADINGS = {
    "Summary": "summary|profile|objective|professional summary|about me|career objective",
    "Skills": "skills|technical skills|core competencies|technologies|key skills|expertise",
    "Experience": "experience|work history|employment history|work experience|professional experience|internships?|employment",
    "Projects": "projects|personal projects|academic projects|selected projects",
    "Education": "education|academic background|qualifications|educational qualifications",
    "Certifications": "certifications?|licenses|courses",
    "Achievements": "achievements|awards|accomplishments",
    "Languages": "languages",
}


def extract(raw, kind):
    warnings = []
    if kind == "pdf" and raw.startswith(b"%PDF-"):
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            if doc.needs_pass or doc.is_repaired or not 1 <= len(doc) <= 15:
                raise Invalid("Use an intact, unlocked PDF of 1–15 pages.")
            lines = []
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
                lines.extend(b[4] for b in blocks)
                if sum(map(len, lines)) > 80000:
                    raise Invalid("Document text exceeds 80,000 characters.")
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
    if (
        len(re.findall(r"[a-zA-Z]{2,}", text)) < 12
        or text.count("�") > len(text) * 0.02
    ):
        raise Invalid(
            "Too little readable English text. Export a text-based document. OCR is unavailable."
        )
    return text, sorted(set(warnings))


def sections(text):
    group = "Header"
    result = {group: []}
    for line in text.splitlines():
        line = line.strip(" \t•–-")
        if not line:
            continue
        for key, names in HEADINGS.items():
            m = re.fullmatch(rf"(?:{names})\s*(?::\s*(.*))?", line, re.IGNORECASE)
            if m:
                group, line = key, m[1] or ""
                break
        if line:
            result.setdefault(group, []).append(line)
    return {k: "\n".join(v) for k, v in result.items() if v}
