import base64
import json
import sys
import textwrap

import pymupdf

from .parser import Invalid, extract
from .score import analyze


def report(r):
    with pymupdf.open() as doc:
        y = 900

        def line(value, size=11):
            nonlocal y, page
            for t in textwrap.wrap(value, width=920 // size):
                if y > 775:
                    page = doc.new_page()
                    y = 60
                page.insert_text((46, y), t, fontsize=size, color=(0.09, 0.18, 0.37))
                y += size + 6

        page = None
        line(
            "SkillLens   /   "
            + r["mode"]
            + "   /   "
            + str(r["score"])
            + " out of 100",
            20,
        )
        line(
            "Self-help estimate v"
            + r["version"]
            + ". No employer ATS or hiring prediction."
        )
        line("Weighted mean of active checks. Excluded: " + ", ".join(r["excluded"]))
        for row in r["categories"]:
            y += 10
            line(f"{row['name']}   {row['percent']}%   (weight {row['weight']})", 14)
            line(row["location"] + " - " + row["evidence"])
            if row["action"]:
                line(row["priority"] + ": " + row["action"])
        for k in ("skills", "matched", "required", "preferred"):
            if r[k]:
                line(
                    ("Missing " if k in ("required", "preferred") else "")
                    + k
                    + ": "
                    + ", ".join(r[k])
                )
        evidence = r.get("skillEvidence", {})
        if evidence:
            line("Practical skill evidence", 14)
            line(
                "Action examples detected: "
                + (", ".join(evidence["examples"]) or "None detected")
            )
            line(
                "Mentioned only: "
                + (", ".join(evidence["mentionedOnly"]) or "None detected")
            )
            line(
                "If you used a listed skill, show a real task, tool and verified result. Wording is not proof of proficiency."
            )
        return base64.b64encode(doc.tobytes()).decode()


if __name__ == "__main__":
    try:
        from .details import details
        from .limits import constrain
        from .progress import emit

        constrain()
        raw = sys.stdin.buffer.read()
        offset = int(sys.argv[2])
        jd = raw[:offset].decode()
        emit("extract")
        text, warnings = extract(raw[offset:], sys.argv[1])
        result = analyze(text, warnings, jd, emit)
        result["details"] = details(result["sections"], text)
        emit("report")
        result["pdf"] = report(result)
    except Invalid as e:
        result = {"error": str(e)}
    except Exception:  # noqa: BLE001 - sanitize third-party parser errors at this subprocess boundary
        result = {
            "error": "Cannot read document. Check for corruption or password protection."
        }
    print(json.dumps(result))
