"""Print-ready SkillLens report; uses no remote fonts, assets or document text."""

import base64
import re
import unicodedata

import pymupdf as pdf

INK = (0.10, 0.15, 0.25)
MUTED = (0.30, 0.36, 0.46)
ACCENT = (0.25, 0.31, 0.85)
PALE = (0.94, 0.95, 0.99)
LINE = (0.85, 0.88, 0.93)
WHITE = (1, 1, 1)
PAGE_W, PAGE_H = 595, 842
MARGIN = 42
RIGHT = PAGE_W - MARGIN
BOTTOM = 772
BODY_W = RIGHT - MARGIN


def clean(value):
    value = unicodedata.normalize("NFKC", str(value))
    for old, new in (
        ("\u2013", "-"),
        ("\u2014", "-"),
        ("\u2019", "'"),
        ("\u201c", '"'),
        ("\u201d", '"'),
        ("\u2022", "-"),
    ):
        value = value.replace(old, new)
    return re.sub(
        r"\s+", " ", value.encode("cp1252", errors="replace").decode("cp1252")
    ).strip()


def wrapped(value, width, size=10, font="helv"):
    lines, line = [], ""
    for word in clean(value).split():
        if pdf.get_text_length(word, fontname=font, fontsize=size) > width:
            if line:
                lines.append(line)
                line = ""
            part = ""
            for char in word:
                if (
                    pdf.get_text_length(part + char, fontname=font, fontsize=size)
                    > width
                ):
                    lines.append(part)
                    part = char
                else:
                    part += char
            line = part
            continue
        candidate = (line + " " + word).strip()
        if (
            line
            and pdf.get_text_length(candidate, fontname=font, fontsize=size) > width
        ):
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines or [""]


class Layout:
    def __init__(self, doc, mode):
        self.doc, self.mode = doc, mode
        self.new_page()

    def new_page(self):
        self.page = self.doc.new_page(width=PAGE_W, height=PAGE_H)
        self.page.draw_rect(pdf.Rect(0, 0, PAGE_W, 8), color=None, fill=ACCENT)
        self.put(MARGIN, 34, "SkillLens", 16, "hebo", INK)
        self.put(
            MARGIN, 49, "RESUME INTELLIGENCE  /  PERSONAL REVIEW", 8, "helv", MUTED
        )
        self.page.draw_line((MARGIN, 62), (RIGHT, 62), color=LINE, width=0.8)
        self.y = 82

    def put(self, x, y, text, size=10, font="helv", color=INK):
        self.page.insert_text(
            (x, y), clean(text), fontsize=size, fontname=font, color=color
        )

    def ensure(self, height):
        if self.y + height > BOTTOM:
            self.new_page()

    def heading(self, title, description=""):
        lines = wrapped(description, BODY_W, 10) if description else []
        self.ensure(108 + 14 * len(lines))
        self.put(MARGIN, self.y + 16, title, 17, "hebo", INK)
        self.y += 27
        for line in lines:
            self.put(MARGIN, self.y + 10, line, 10, color=MUTED)
            self.y += 14
        self.y += 7

    def paragraph(self, value, x=MARGIN, width=BODY_W, size=10, color=MUTED):
        for line in wrapped(value, width, size):
            self.ensure(size + 5)
            self.put(x, self.y + size, line, size, color=color)
            self.y += size + 5
        self.y += 3

    def overview(self, r):
        self.ensure(154)
        top = self.y
        self.page.draw_rect(
            pdf.Rect(MARGIN, top, RIGHT, top + 132), fill=PALE, color=LINE, width=0.8
        )
        self.put(MARGIN + 18, top + 23, self.mode.upper(), 10, "hebo", ACCENT)
        self.put(MARGIN + 18, top + 70, r["score"], 38, "hebo", INK)
        self.put(MARGIN + 105, top + 69, "/ 100", 17, "helv", MUTED)
        bar = pdf.Rect(MARGIN + 18, top + 88, RIGHT - 18, top + 98)
        self.page.draw_rect(bar, fill=LINE, color=None)
        if r["score"] > 0:
            self.page.draw_rect(
                pdf.Rect(
                    bar.x0,
                    bar.y0,
                    bar.x0 + bar.width * min(100, max(0, r["score"])) / 100,
                    bar.y1,
                ),
                fill=ACCENT,
                color=None,
            )
        self.put(
            MARGIN + 18,
            top + 117,
            "Scoring methodology v" + r["version"],
            10,
            color=MUTED,
        )
        self.y += 145
        self.paragraph(
            "Applicant self-help estimate only. No employer ATS simulation or hiring prediction."
        )

    def category(self, row):
        # A compact row fits the entire score breakdown on the first page.
        self.ensure(42)
        top = self.y
        self.put(MARGIN, top + 10, row["name"], 11, "hebo")
        label = f"{row['percent']:g}%"
        self.put(
            RIGHT - pdf.get_text_length(label, fontname="hebo", fontsize=11),
            top + 10,
            label,
            11,
            "hebo",
            ACCENT,
        )
        self.put(MARGIN, top + 25, f"Weight {row['weight']}", 9, color=MUTED)
        bar = pdf.Rect(MARGIN + 105, top + 18, RIGHT, top + 24)
        self.page.draw_rect(bar, fill=LINE, color=None)
        if row["percent"] > 0:
            self.page.draw_rect(
                pdf.Rect(
                    bar.x0,
                    bar.y0,
                    bar.x0 + bar.width * min(100, max(0, row["percent"])) / 100,
                    bar.y1,
                ),
                fill=ACCENT,
                color=None,
            )
        self.y += 39

    def card(self, title, badge, fields):
        # Split a long card into bounded continuation blocks instead of clipping.
        content = []
        for label, value in fields:
            content.append((label, 9, "hebo", ACCENT))
            content.extend(
                (line, 10, "helv", INK) for line in wrapped(value, BODY_W - 26, 10)
            )
        while content:
            self.ensure(94)
            available = max(1, int((BOTTOM - self.y - 54) / 15))
            if (
                available < len(content)
                and content[available - 1][2] == "hebo"
                and available > 1
            ):
                available -= 1
            group, content = content[:available], content[available:]
            top = self.y
            height = 51 + 15 * len(group)
            self.page.draw_rect(
                pdf.Rect(MARGIN, top, RIGHT, top + height),
                color=LINE,
                fill=WHITE,
                width=0.8,
            )
            self.put(MARGIN + 13, top + 16, badge.upper(), 9, "hebo", ACCENT)
            self.put(MARGIN + 13, top + 36, title, 13, "hebo")
            for i, (line, size, font, color) in enumerate(group):
                self.put(MARGIN + 13, top + 51 + 15 * i, line, size, font, color)
            self.y += height + 12
            if content:
                title = title.replace(" (continued)", "") + " (continued)"

    def finish(self):
        for i, page in enumerate(self.doc):
            page.draw_line((MARGIN, 788), (RIGHT, 788), color=LINE, width=0.8)
            page.insert_text(
                (MARGIN, 807),
                "SkillLens  |  Personal resume review",
                fontsize=9,
                color=MUTED,
            )
            label = f"{i + 1} / {len(self.doc)}"
            page.insert_text(
                (RIGHT - pdf.get_text_length(label, fontsize=9), 807),
                label,
                fontsize=9,
                color=MUTED,
            )


def report(r):
    with pdf.open() as doc:
        layout = Layout(doc, "Job match" if r["mode"] == "job" else "Resume review")
        layout.overview(r)
        layout.heading(
            "Score breakdown",
            "Weighted average of available checks; scores are not hiring probabilities.",
        )
        for row in r["categories"]:
            layout.category(row)
        if r["excluded"]:
            layout.paragraph("Not scored: " + ", ".join(r["excluded"]))
        layout.heading(
            "Skills overview",
            "Review recognized terms and match gaps, then check your practical evidence.",
        )
        summary = [("Recognized in resume", ", ".join(r["skills"]) or "None detected")]
        if r["mode"] == "job":
            summary.extend(
                [
                    ("Matched job skills", ", ".join(r["matched"]) or "None"),
                    ("Missing required skills", ", ".join(r["required"]) or "None"),
                    ("Missing preferred skills", ", ".join(r["preferred"]) or "None"),
                ]
            )
        layout.card("Recognized skills and gaps", "Skill summary", summary)
        evidence = r.get("skillEvidence", {})
        if evidence:
            layout.heading(
                "Practical skill evidence",
                "Detected action examples are not independent proof of proficiency.",
            )
            layout.card(
                "Skills with examples",
                "Evidence",
                [
                    (
                        "Action examples detected",
                        ", ".join(evidence["examples"]) or "None detected",
                    ),
                    (
                        "Mentioned only",
                        ", ".join(evidence["mentionedOnly"]) or "None detected",
                    ),
                ],
            )
        layout.heading(
            "Recommended Improvements",
            "Start with the highest-priority scored items; additional guidance does not change your score.",
        )
        priority = {"Critical": 0, "Important": 1, "Optional": 2}
        actions = sorted(
            (row for row in r["categories"] if row["action"]),
            key=lambda row: (
                priority.get(row["priority"], 3),
                -(100 - row["percent"]) * row["weight"],
            ),
        )
        for row in actions:
            layout.card(
                row["name"],
                f"{row['priority']} priority | {row['percent']:g}% score",
                [
                    ("What we found", row["location"] + " - " + row["evidence"]),
                    ("What to improve", row["action"]),
                ],
            )
        if evidence.get("mentionedOnly"):
            layout.card(
                "Strengthen your skill evidence",
                "Additional suggestion | not scored",
                [
                    ("What we found", ", ".join(evidence["mentionedOnly"])),
                    (
                        "What to improve",
                        "If you used these skills, describe the task, tool and actual result. Example: Built [project] using [skill] to achieve [verified result].",
                    ),
                ],
            )
        if not actions and not evidence.get("mentionedOnly"):
            layout.paragraph(
                "No improvements flagged. Review every fact for accuracy before applying."
            )
        layout.paragraph(
            "Only add accurate, verifiable skills and achievements. These suggestions are not hiring predictions."
        )
        layout.finish()
        return base64.b64encode(doc.tobytes(deflate=True, garbage=3)).decode()
