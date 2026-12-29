"""Unscored hints only. Never pass these fields to scoring or history."""

import re


def details(sections, text):
    header = sections.get("Header", "").splitlines()
    education = sections.get("Education", "")
    work = sections.get("Experience", "")
    patterns = {
        "Email": (text, r"[\w.+-]+@[\w.-]+\.\w+"),
        "Phone": (text, r"\+?\d(?:[ ().-]*\d){9,13}"),
        "Profile links": (
            text,
            r"(?:https?://|www\.|linkedin\.com/|github\.com/)[^\s|]+",
        ),
        "Degree line": (
            education,
            r"^.*\b(?:bachelor\w*|master\w*|phd|mba|b\.?sc|m\.?sc|b\.?tech)\b.*$",
        ),
        "Education years": (education, r"\b(?:19|20)\d\d\b"),
        "Employment dates": (
            work,
            r"\b(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+)?(?:19|20)\d\d\b|\bpresent\b",
        ),
        "Possible titles": (
            work,
            r"^.{0,60}\b(?:engineer|developer|analyst|manager|intern|designer|consultant)\b.{0,40}$",
        ),
    }
    result = {}
    if header and len(header[0]) < 70 and not re.search(r"[@\d:/]", header[0]):
        result["Possible name"] = header[0]
    for label, (value, pattern) in patterns.items():
        found = re.findall(pattern, value, re.IGNORECASE | re.MULTILINE)
        if found:
            result[label] = " · ".join(dict.fromkeys(found[:8]))
    return result
