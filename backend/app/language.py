"""Small offline English rules. Never infer identity or call external services."""

import re

RULES = [
    (r"\b(the|a|an|to|of|for|in|and|with)[ \t]+\1\b", "Remove the repeated word"),
    (r"\bI[ \t]+(?:has|is)\b", "Check agreement (I have or I am)"),
    (
        r"\b(?:we|they)[ \t]+(?:has|is|was)\b",
        "Use have, are or were with a plural subject",
    ),
    (r"\b(?:responsable|responisble)\b", "Check spelling of responsible"),
    (r"\b(?:managment|mangement)\b", "Check spelling of management"),
    (r"\brecieved\b", "Check spelling of received"),
    (r"\bseperate\b", "Check spelling of separate"),
]


def grammar(sections, skill_pattern):
    prose = [
        (key, line)
        for key in ("Summary", "Experience", "Projects", "Achievements")
        for line in sections.get(key, "").splitlines()
    ]
    if (
        len(
            set(
                re.findall(
                    r"[a-z]{2,}",
                    skill_pattern.sub(" ", " ".join(line for _, line in prose)).lower(),
                )
            )
        )
        < 3
    ):
        return None
    hints = []
    for rule, advice in RULES:
        for key, line in prose:
            match = re.search(rule, line, re.IGNORECASE)
            if match:
                hints.append(f"{key}: '{match[0]}' - {advice}.")
                break
    return hints[:4]


# Curated verb and object families keep comparison limited to work activities.
ACTIONS = {
    "build": "build builds building built develop develops developing developed create created creating",
    "analyze": "analyze analyzes analyzed analyzing analyse analysed analysing",
    "automate": "automate automates automated automating",
    "manage": "manage manages managed managing lead led leading",
    "deploy": "deploy deploys deployed deploying",
    "design": "design designs designed designing",
    "test": "test tests tested testing",
}
OBJECTS = [
    "api",
    "report",
    "dashboard",
    "pipeline",
    "service",
    "application",
    "system",
    "team",
    "project",
    "database",
    "model",
    "campaign",
    "budget",
    "dataset",
]
VERBS = {word: key for key, forms in ACTIONS.items() for word in forms.split()}
NOUNS = {form: key for key in OBJECTS for form in (key, key + "s")}


NEGATIVE = re.compile(
    r"\b(no|never|not|without|lack\w*|none|unable|avoid\w*|zero|cannot|neither|nor|failed|except|only observed)\b|n['’]t\b"
)


def duties(text):
    pairs = set()
    for clause in re.split(r"[\n.;!?]", text.lower()):
        if NEGATIVE.search(clause):
            continue
        words = re.findall(r"[a-z]+", clause)
        for index, word in enumerate(words):
            if word in VERBS:
                for following in words[index + 1 : index + 6]:
                    if following in VERBS:
                        break
                    if following in NOUNS:
                        pairs.add((VERBS[word], NOUNS[following]))
                        break
    return pairs


def duty_note(work, job):
    requested = duties(job)
    if not requested:
        return ""
    found = duties(work) & requested
    missing = ", ".join(" ".join(pair) for pair in sorted(requested - found)[:4])
    return (
        f" Lexical duty hints (unscored): {len(found)}/{len(requested)} verb-object pairs."
        + (f" Check examples for: {missing}." if missing else "")
    )
