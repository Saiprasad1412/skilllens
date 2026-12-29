import json
import re
from pathlib import Path

from .language import duty_note, grammar
from .parser import sections

HERE = Path(__file__).parent
WEIGHTS = json.loads((HERE / "weights.json").read_text())
aliases = {}
for row in (HERE.parents[1] / "data/skills/aliases.txt").read_text().splitlines():
    for alias in row.split("|"):
        aliases[alias.lower()] = row.split("|")[0]
pattern = re.compile(
    r"(?<![\w+#])(?:"
    + "|".join(map(re.escape, sorted(aliases, key=len, reverse=True)))
    + r")(?![\w+#])",
    re.IGNORECASE,
)


def skills(text):
    return {
        aliases[m[0].lower()] for m in pattern.finditer(re.sub(r"[ \t]+", " ", text))
    }


def requirements(jd):
    required, preferred = set(), set()
    target = required
    jd = re.sub(
        r"(?i)\b(required|preferred|mandatory|optional|bonus|nice.to.have)\s*:",
        r"\n\1:",
        jd,
    )
    for line in re.split(
        r"[\n;]|[.]\s+|,(?=[^,;\n]*\b(?:preferred|required|optional)\b)",
        jd,
        flags=re.IGNORECASE,
    ):
        if re.search(
            r"preferred|nice.to.have|bonus|optional|a plus", line, re.IGNORECASE
        ):
            target = preferred
        elif re.search(r"required|must.have|mandatory|essential", line, re.IGNORECASE):
            target = required
        target.update(skills(line))
    return required, preferred - required


def degree(text):
    return set(
        re.findall(
            r"\b(?:bachelor|master|phd|doctorate|mba|bsc|msc|btech)\b",
            text.lower()
            .replace(".", "")
            .replace("bachelors", "bachelor")
            .replace("masters", "master"),
        )
    )


def analyze(text, warnings, jd="", notify=lambda stage: None):
    notify("parse")
    s = sections(text)
    work = "\n".join(s.get(k, "") for k in ("Experience", "Projects", "Achievements"))
    # Require some non-keyword context before treating a line as work evidence.
    work = "\n".join(
        line
        for line in work.splitlines()
        if len(set(re.findall(r"[a-z]{2,}", pattern.sub(" ", line).lower()))) >= 2
    )
    body = "\n".join(v for k, v in s.items() if k != "Header")
    notify("skills")
    have = skills(body)
    req, pref = requirements(jd)
    need = req | pref
    mode = "job" if jd.strip() else "general"
    notify("score")
    weights = WEIGHTS[mode]
    rows = []

    def check(name, ratio, why, fix, where):
        if name in weights:
            rows.append(
                {
                    "name": name,
                    "weight": weights[name],
                    "percent": round(100 * ratio, 2),
                    "evidence": why,
                    "action": fix if ratio < 1 else "",
                    "location": where,
                }
            )

    check(
        "Readability",
        1 - 0.25 * sum(not w.startswith("English OCR") for w in warnings),
        " ".join(warnings) or "Readable text, no layout flags detected.",
        "Simplify layout so parsers can preserve reading order.",
        "Document",
    )
    missing = [k for k in ("Skills", "Education") if not s.get(k)]
    if not work:
        missing.append("Experience or Projects")
    check(
        "Completeness",
        1 - len(missing) / 3,
        "Missing: " + ", ".join(missing)
        if missing
        else "All three core areas detected.",
        "Add clearly labeled sections to make evidence easy to locate.",
        "Section headings",
    )
    # Use the same distinct recognized skills shown in the report. Whether a
    # dedicated section was detected is already checked under Completeness.
    check(
        "Skills",
        min(len(have), 3) / 3,
        f"{len(have)} distinct recognized skills detected across resume sections (target 3).",
        "If relevant, add other tools you can demonstrate. Review the recognized "
        "skills list and extracted text before editing.",
        "Recognized resume sections",
    )
    verbs = re.findall(
        r"\b(?:built|created|designed|developed|led|reduced|improved|implemented|managed|analyzed|automated|delivered|launched|increased|trained|deployed|optimized)\b",
        work,
        re.IGNORECASE,
    )
    metric = re.search(
        r"\b\d+(?:\.\d+)?(?:%| (?:users|clients|teams|hours|days|customers|records|requests|seconds)\b)",
        work,
        re.IGNORECASE,
    )
    detail = len(set(re.findall(r"[a-z]{3,}", pattern.sub(" ", work).lower())))
    check(
        "Work samples",
        min(detail / 20, 1),
        f"{detail} distinct non-skill words of 3+ letters (target 20).",
        "Describe the task, method and result to give context. Coursework counts.",
        "Experience, projects & achievements",
    )
    check(
        "Impact",
        (bool(verbs) + bool(metric)) / 2,
        f"Action verb: {verbs[0] if verbs else 'none detected'}. Measured result: {metric[0] if metric else 'none detected'}.",
        "Show ownership with an action verb and a verified quantity, e.g. Built [tool] for [users].",
        "Experience, projects & achievements",
    )
    email = bool(re.search(r"[\w.+-]+@[\w.-]+\.\w+", text))
    phone = bool(re.search(r"(?<!\d)(?:\d[ ().-]*){9,14}\d(?!\d)", text))
    check(
        "Contact",
        (email + phone) / 2,
        f"Email {'found' if email else 'missing'}, phone {'found' if phone else 'missing'}.",
        "Include a working email and phone so readers can reach you.",
        "Document",
    )
    hints = grammar(s, pattern)
    if hints is not None:
        check(
            "Grammar",
            1 - len(hints) / 4,
            "Limited English rules. "
            + (" ".join(hints) or "No matching issues detected."),
            "Review each suggestion in context before editing.",
            "Summary and work sections",
        )
    if need:
        groups = [(g, w) for g, w in [(req, 3), (pref, 1)] if g]
        ratio = sum(w * len(have & g) / len(g) for g, w in groups) / sum(
            w for _, w in groups
        )
        check(
            "Skill match",
            ratio,
            f"Required {len(req & have)}/{len(req)}, preferred {len(pref & have)}/{len(pref)}. Active groups weighted 3:1.",
            "Review gaps below. Add only skills you can demonstrate.",
            "Recognized sections",
        )
        covered = skills(work) & need
        check(
            "Relevant work",
            len(covered) / len(need),
            f"{len(covered)}/{len(need)} job skills in work examples. Unshown: "
            + ", ".join(sorted(need - covered))
            + duty_note(work, jd),
            "Connect tools to concrete outcomes so readers can verify practical use.",
            "Experience, projects & achievements",
        )
    if degree(jd):
        check(
            "Education",
            bool(degree(jd) & degree(s.get("Education", ""))),
            "Job degree terms: "
            + ", ".join(sorted(degree(jd)))
            + ". Resume: "
            + (", ".join(sorted(degree(s.get("Education", "")))) or "none"),
            "Check degree wording and equivalent qualifications manually.",
            "Education",
        )
    if mode == "job" and not need and not degree(jd):
        from .parser import Invalid

        raise Invalid(
            "No supported skills or degrees found. Include specific job requirements."
        )
    total = sum(r["weight"] for r in rows)
    for r in rows:
        loss = (100 - r["percent"]) * r["weight"] / total
        r["priority"] = (
            "Critical" if loss >= 15 else "Important" if loss >= 5 else "Optional"
        )
    return {
        "version": "1.4",
        "mode": mode,
        "score": round(sum(r["weight"] * r["percent"] for r in rows) / total),
        "categories": rows,
        "excluded": sorted(set(weights) - {r["name"] for r in rows}),
        "skills": sorted(have),
        "matched": sorted(have & need),
        "required": sorted(req - have),
        "preferred": sorted(pref - have),
        "sections": s,
        "text": text,
    }
