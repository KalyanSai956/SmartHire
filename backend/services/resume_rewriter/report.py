"""Versioned, deterministic ATS estimate and source-linked feedback."""

import re
from collections import defaultdict

from .matching import DOMAIN, NOISE, tokens

VERSION = 7
COUNTS = [
    "users",
    "records",
    "students",
    "resumes",
    "requests",
    "customers",
    "clients",
    "tickets",
    "transactions",
    "documents",
    "patients",
    "orders",
    "employees",
    "reports",
    "images",
    "samples",
    "dashboards",
    "accounts",
    "participants",
]
GRAMMAR = [
    (
        re.compile(r"\b(the|a|an|to|for|with|and|of|in)\s+\1\b", re.IGNORECASE),
        "Check for a repeated word.",
    ),
    (
        re.compile(
            r"\b(?:was|were|is|are|has|have)\s+(?:build|write|create|develop|implement|manage|design)\b",
            re.IGNORECASE,
        ),
        "Check the verb form after the helping verb.",
    ),
    (
        re.compile(
            r"\b(?:a (?:application|interface|automated|internal|existing)|an (?:project|system|dashboard|platform))\b",
            re.IGNORECASE,
        ),
        "Check the article before this word.",
    ),
    (
        re.compile(
            r"\b(?:recieved|acheived|developped|sucessfully|managment|responsibile|seperate|experiance)\b",
            re.IGNORECASE,
        ),
        "Check the spelling of this word.",
    ),
]

WORK = {"experience", "projects", "activities", "achievements"}
ACTION = re.compile(
    r"^(?:I )?(?:contributed|participated|achieved|administered|advised|analyzed|analysed|architected|assisted|automated|built|coached|collaborated|completed|conducted|configured|coordinated|created|cut|delivered|deployed|designed|developed|directed|drove|engineered|established|evaluated|executed|facilitated|founded|generated|grew|handled|helped|identified|implemented|improved|increased|integrated|introduced|launched|led|maintained|managed|mentored|migrated|monitored|negotiated|operated|optimized|organised|organized|oversaw|owned|planned|prepared|presented|processed|produced|provided|published|raised|reduced|reported|researched|resolved|reviewed|saved|scaled|shipped|sold|streamlined|supported|tested|tracked|trained|used|utilized|utilised|validated|wrote|build|create|design|develop|lead|manage|maintain|support|deliver|coordinate|implement|oversee|analyze)\b",
    re.IGNORECASE,
)
# Unit-bearing quantities only. A year, version or phone number isn't an outcome.
SCALE = re.compile(
    r"(?<![\w.])(?:[$€£₹]\s*\d|(?:\d[\d,]*(?:\.\d+)?)\s*(?:%|[x×]\b|(?:[km]\s*)?(?:users?|teams?|clients?|customers?|projects?|orders?|accounts?|students?|patients?|hours?|days?|minutes?|seconds?|records?|resumes?|documents?|images?|samples?|requests?|reports?|dashboards?|transactions?|tickets?|employees?|ms|gb|mb|tb)\b))",
    re.IGNORECASE,
)
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.\w+")
PHONE = re.compile(r"(?<!\w)\+?\d(?:[\s().-]*\d){8,14}(?!\w)")
NEGATIVE = re.compile(
    r"\b(?:no (?:prior )?(?:experience|knowledge|exposure)(?: with| of| in)?|never used|unfamiliar with|without|not familiar with|no hands-on experience with|have not used|do not use|not proficient in)\b",
    re.IGNORECASE,
)
URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)


def positive_terms(text):
    # Don't give credit for a URL slug or explicit disclaimers.
    words = set()
    for part in re.split(r"[;\n]|(?<=[.!?])\s+", EMAIL.sub("", URL.sub("", text))):
        words.update(tokens(NEGATIVE.split(part, maxsplit=1)[0]))
    return words


def display_kind(block, field="current"):
    if field == "current" and block.get("as_bullet") and block[field] != block["text"]:
        return "bullet"
    return block["kind"]


def score(data, field):
    blocks = [b for b in data["blocks"] if b[field].strip()]
    terms = list(dict.fromkeys(data["terms"]))
    wanted = set(terms)
    occurrences = defaultdict(list)
    examples = defaultdict(list)
    headings = set()
    populated = set()
    work = []
    long_lines = []
    metrics = []
    active = []
    lengths = []
    headers = []
    unreadable = []
    for b in blocks:
        text = b[field].strip()
        idx = b["idx"]
        section = b["section_key"]
        kind = display_kind(b, field)
        if re.search(r"\ufffd|\(cid:\d+\)", text):
            unreadable.append(idx)
        if kind == "heading":
            headings.add(section)
            continue
        if kind in {"header_name", "header"} or section == "links":
            headers.append(text)
            continue
        if section:
            populated.add(section)
        hits = wanted & positive_terms(text)
        for term in hits:
            occurrences[term].append(idx)
        if kind not in {"bullet", "paragraph"} or section not in WORK:
            continue
        work.append(b)
        if ACTION.search(text):
            active.append(idx)
        if (
            SCALE.search(text)
            or re.search(
                r"(?<![\w.])\d[\d,]*[+]?\s+(?:(?:active|unique|daily|weekly|monthly|concurrent|new|registered|test|training|support|financial|customer|historical|labeled) )?(?:participants?|users?|samples?|records?|tickets?|customers?|transactions?|orders?|images?|students?)\b",
                text,
                re.IGNORECASE,
            )
            or re.search(rf"\b(?:{'|'.join(COUNTS)}): [0-9]+", text, re.IGNORECASE)
        ):
            metrics.append(idx)
        sizes = [
            len(s.split())
            for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
            if s.strip()
        ]
        lengths.extend(sizes)
        if max(sizes, default=0) > 25:
            long_lines.append(idx)
        # A bare list beneath a project is still only a mention.
        if ACTION.search(text) or (
            len(text.split()) >= 5
            and re.search(
                r"\b(?:using|via|with|for|through|by|to)\b", text, re.IGNORECASE
            )
        ):
            for term in hits:
                examples[term].append(idx)

    matched = [t for t in terms if t in occurrences]
    missing = [t for t in terms if t not in occurrences]
    evidence = [t for t in matched if t in examples]
    listed = [t for t in matched if t not in examples]
    n = len(work)
    distinct = headings & populated - {"other", "links"}
    bullets = sum(display_kind(b, field) == "bullet" for b in work)
    contact = " ".join(headers)
    has_name = any(
        b["kind"] == "header_name"
        and re.search(r"[^\W\d_]", b[field])
        and not EMAIL.search(b[field])
        for b in blocks
    )
    has_email = bool(EMAIL.search(contact))
    has_phone = bool(PHONE.search(contact))
    contact_ok = has_email or has_phone
    readable = bool(blocks) and not unreadable
    structured = bool(distinct)
    checks = [
        ("Name line detected", has_name),
        ("Email or phone detected", contact_ok),
        ("Recognizable section headings", structured),
        ("No unreadable character markers", readable),
    ]
    clarity = sum(min(1, 25 / size) for size in lengths) / max(1, len(lengths))
    # Lock the track to the input so that cutting the last job cannot change
    # the weights halfway through a comparison.
    experienced = any(
        b["section_key"] == "experience"
        and b["kind"] in {"entry", "bullet", "paragraph"}
        and b["text"].strip()
        for b in data["blocks"]
    )
    project_cap, content_cap = (10, 10) if experienced else (20, 15)
    required = set((data.get("profile") or {}).get("required", []))
    weight = {t: 2 if t in required else 1 for t in terms}

    def coverage(found, pool=terms):
        return sum(weight[t] for t in pool if t in found) / max(
            1, sum(weight[t] for t in pool)
        )

    skills = [t for t in terms if t in DOMAIN] or terms
    skill_share = (coverage(matched, skills) + coverage(evidence, skills)) / 2
    sections = {b["idx"]: b["section_key"] for b in work}
    rows = data.get("relevance")
    if rows:
        # A verified paraphrase inherits its source's meaning. A removed line
        # cannot contribute. A similarity never creates a keyword or a fact.
        best = [
            max((value for value, idx in row if idx in sections), default=0)
            for row in rows
        ]
        relevance = sum(min(1, value) for value in best) / len(rows)
        method = "Semantic relevance"
        detail = (
            f"Mean best MiniLM similarity across {len(rows)} job requirements "
            "and retained source examples. Verified rewrites keep their source similarity."
        )
    else:
        relevance = coverage(evidence)
        method = "Evidence relevance"
        detail = (
            "No saved MiniLM comparisons. Using weighted job terms supported "
            "by examples as a fallback."
        )
    categories = [
        (method, round(20 * relevance), 20, detail),
        (
            "Skill evidence",
            round(20 * skill_share),
            20,
            (
                f"{len(set(skills) & set(matched))} of {len(skills)} target skills appear. "
                f"{len(set(skills) & set(evidence))} have supporting examples. "
                "Mentions and supporting examples each contribute up to 10 points."
            ),
        ),
        (
            "Job keywords",
            round(15 * coverage(matched)),
            15,
            f"{len(matched)} of {len(terms)} distinct job terms appear, including recognized equivalents.",
        ),
    ]
    for key, label, cap in (
        ("projects", "Project relevance", project_cap),
        ("experience", "Work experience", 15 if experienced else 0),
    ):
        if not cap:
            continue
        supported = [
            t for t, ids in examples.items() if any(sections[i] == key for i in ids)
        ]
        categories.append(
            (
                label,
                round(cap * coverage(supported)),
                cap,
                f"{len(supported)} of {len(terms)} job terms have supporting examples in {key}.",
            )
        )
    alignment = sum(row[1] for row in categories)
    alignment_cap = sum(row[2] for row in categories)
    content = (
        0.4 * len(active) / max(1, n)
        + 0.3 * clarity
        + 0.3 * min(1, len(metrics) / max(1, min(5, n)))
    )
    formatting = (
        sum(ok for _, ok in checks)
        + 2 * min(1, len(distinct) / 3)
        + 4 * bullets / max(1, n)
    )
    categories.extend(
        [
            (
                "Content quality",
                round(content * content_cap),
                content_cap,
                f"{len(active)} of {n} examples open with an action. {len(metrics)} include a measure of scale or impact. {len(long_lines)} have a sentence over 25 words.",
            ),
            (
                "ATS formatting",
                round(formatting),
                10,
                (
                    f"{sum(ok for _, ok in checks)} of 4 parsing checks passed. "
                    f"{len(distinct)} populated standard sections. {bullets} of {n} examples use bullets."
                ),
            ),
        ]
    )
    quality = sum(row[1] for row in categories) - alignment
    issues = []

    def advise(title, body, ids=()):
        issues.append({"title": title, "body": body, "ids": list(ids)[:3]})

    grammar = []
    for b in blocks:
        if b["kind"] not in ("bullet", "paragraph"):
            continue
        for pattern, message in GRAMMAR:
            match = pattern.search(b[field])
            if match:
                grammar.append({"id": b["idx"], "phrase": match[0], "message": message})
    if field == "current" and "language_flags" in data:
        grammar = data["language_flags"]
    if grammar:
        advise(
            "Review grammar and spelling",
            "Review the flagged phrases in context before changing your wording.",
            [g["id"] for g in grammar],
        )
    if unreadable:
        advise(
            "Check the extracted text",
            "Some characters could not be read. Compare these lines with your source or upload a text-based DOCX.",
            unreadable,
        )
    if not contact_ok:
        advise(
            "Check your contact information",
            "No email or phone was detected in the header. Confirm that a recruiter can reach you in the downloaded PDF.",
        )
    if not has_name:
        advise(
            "Check the name line",
            "Make sure your name appears as selectable text above your contact details.",
        )
    if len(distinct) < 3 and work:
        advise(
            "Check your section labels",
            "Use recognizable headings for the sections you have, such as Experience, Education and Skills. Do not add empty sections.",
        )
    if not work:
        advise(
            "Make your experience easier to find",
            "Use a standard Experience or Projects heading. Describe what you did in separate bullets.",
        )
    role_words = {
        "engineer",
        "manager",
        "analyst",
        "developer",
        "designer",
        "senior",
        "junior",
        "specialist",
        "associate",
        "lead",
        "consultant",
        "director",
        "intern",
        "assistant",
        "officer",
        "coordinator",
        "administrator",
    }
    relevant = [t for t in listed if t not in role_words]
    if relevant:
        advise(
            "Show where you used a listed skill",
            "Connect "
            + ", ".join(relevant[:4])
            + " to a specific task or project only if you used it there.",
            dict.fromkeys(occurrences[t][0] for t in relevant[:4]),
        )
    if missing:
        advise(
            "Check the gaps against the job post",
            "No supporting text was found for "
            + ", ".join(missing[:5])
            + ". Leave out any skill you cannot substantiate.",
        )
    weak = [b["idx"] for b in work if b["idx"] not in active]
    if weak:
        advise(
            "Lead with your contribution",
            "Start with a specific action you performed. Keep your level of ownership accurate.",
            weak,
        )
    if long_lines:
        advise(
            "Split long sentences",
            "These examples contain a sentence over 25 words. Separate independent actions while keeping each outcome with its source.",
            long_lines,
        )
    if work and not metrics:
        advise(
            "Add scale if you know it",
            "Consider verified counts, time saved or measured outcomes. Skip estimates you cannot confirm.",
            [work[0]["idx"]],
        )
    if work and not bullets:
        advise(
            "Separate work examples",
            "Use one bullet per contribution to make your work easier to scan.",
        )
    strengths = []
    if evidence:
        strengths.append("Work examples support " + ", ".join(evidence[:5]) + ".")
    if metrics:
        strengths.append(f"Examples with measurable details: {len(metrics)} of {n}.")
    if len(distinct) >= 3:
        strengths.append("At least three standard sections contain readable content.")
    if contact_ok:
        strengths.append("A contact method is visible in the extracted header.")
    return {
        "score": alignment + quality,
        "track": "Experience" if experienced else "Project-focused",
        "job_match": round(100 * alignment / alignment_cap),
        "resume_quality": round(100 * quality / (100 - alignment_cap)),
        "alignment_cap": alignment_cap,
        "points": {f"{name} ({cap})": value for name, value, cap, _ in categories},
        "categories": [
            {"name": name, "points": value, "max": cap, "detail": detail}
            for name, value, cap, detail in categories
        ],
        "matched": matched,
        "missing": missing,
        "evidence": evidence,
        "listed": listed,
        "sources": {
            term: (examples.get(term) or occurrences[term])[:3] for term in matched
        },
        "checks": [{"name": name, "passed": ok} for name, ok in checks],
        "strengths": strengths,
        "actions": issues,
        "grammar": grammar,
    }


def prioritize(data):
    priorities = data.get("priorities", [])
    for tip in reversed(data.get("recommendations", [])):
        if (
            tip not in data["after"]["actions"]
            and data["blocks"][tip["ids"][0]]["current"]
        ):
            data["after"]["actions"].insert(0, tip)
    actions = data["after"]["actions"]
    actions.sort(
        key=lambda a: (
            priorities.index(a["title"])
            if a["title"] in priorities
            else len(priorities)
        )
    )


def refresh_report(data):
    """Rebuild older responses in memory. Reading history never overwrites a run."""
    if data.get("version") != VERSION:
        data.setdefault("previous_score", data.get("after", {}).get("score"))
        if data.get("version", 1) < 2:
            data["terms"] = list(
                dict.fromkeys(t for word in data["terms"] for t in tokens(word))
            )
        data["terms"] = [t for t in data["terms"] if t not in NOISE]
        for group, items in data.get("profile", {}).items():
            data["profile"][group] = [t for t in items if t in data["terms"]]
    data["version"] = VERSION
    data["before"] = score(data, "text")
    data["after"] = score(data, "current")
    prioritize(data)
    return data
