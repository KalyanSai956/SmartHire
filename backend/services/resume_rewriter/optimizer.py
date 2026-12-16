"""Compare a bounded set of verified full-document drafts, preserving user facts."""

import re

from . import hybrid, report
from .matching import tokens


def rank(text, terms):
    lengths = [len(part.split()) for part in re.split(r"(?<=[.!?])\s+", text)]
    return (
        bool(report.ACTION.search(text)),
        -max(0, max(lengths) - 25),
        len(set(tokens(" ".join(text.split()[:12]))) & terms),
        -len(text.split()),
        -len(text.rstrip(".")),
    )


def select(data, choices, confirmed):
    # A source retained by the verifier is never reopened for generation here.
    blocks = data["blocks"]
    terms = set(data["terms"])
    required = set(data["profile"]["required"]) if data.get("profile") else set()
    selected = {}
    pending = {}
    for b in blocks:
        key = str(b["idx"])
        if key not in choices or b["proposal"] == b["text"]:
            continue
        selected[key] = [b["proposal"]]
        for option in choices[key]:
            if option not in b["alternatives"] or option in selected[key]:
                continue
            if b["idx"] not in confirmed and option == b["text"]:
                continue
            if data.get("embedding_model") and option != choices[key][0]:
                if len(pending) < 32:
                    pending[key, option] = (choices[key][0], option)
            else:
                selected[key].append(option)
    for pair in hybrid.validate(pending):
        key, option = pair
        selected[key].append(option)

    # Only unambiguous contributions become bullets. The original view stays intact.
    def trial(lines):
        draft = []
        for block in blocks:
            text = lines.get(str(block["idx"]), block["text"])
            bullet = (
                block["kind"] == "paragraph"
                and block["section_key"] in report.WORK
                and text != block["text"]
                and bool(report.ACTION.search(text))
            )
            draft.append({**block, "current": text, "as_bullet": bullet})
        result = report.score({**data, "blocks": draft}, "current")
        # Required evidence and readability break score ties. Never reward keyword repetition.
        quality = (
            result["score"],
            len(required.intersection(result["evidence"])),
            len(result["matched"]),
            sum(b["current"] == data.get("llm", {}).get(str(b["idx"])) for b in draft),
            -len(result["grammar"]),
            -sum(len(b["current"].split()) for b in draft),
        )
        return quality, draft

    base = {str(i): choices[str(i)][0] for i in confirmed if str(i) in choices}
    plans = [
        {
            k: max(
                options,
                key=lambda text: (text == data.get("llm", {}).get(k), rank(text, terms)),
            )
            for k, options in selected.items()
        },
        {k: options[0] for k, options in selected.items()},
        {
            k: min(options, key=lambda text: len(text.rstrip(".")))
            for k, options in selected.items()
        },
        base,
    ]
    seen = set()
    best = None
    for lines in plans:
        signature = tuple(
            sorted((k, t) for k, t in lines.items() if t != blocks[int(k)]["text"])
        )
        if signature in seen:
            continue
        seen.add(signature)
        quality, draft = trial(lines)
        if best is None or quality > best[0]:
            best = quality, draft
    for b, chosen in zip(blocks, best[1]):
        text = chosen["current"]
        if text == b["text"]:
            b["reason"] = ""
        elif b["idx"] in confirmed:
            b["reason"] = "Includes the numbers you confirmed"
        elif report.ACTION.search(text) and not report.ACTION.search(b["text"]):
            b["reason"] = "Leads with your contribution"
        elif text != b["proposal"]:
            b["reason"] = "Uses a clearer verified version"
        if chosen["as_bullet"]:
            b["reason"] += ". Formatted as a bullet."
            b["as_bullet"] = True
        b["current"] = b["proposal"] = text
    data["compared"] = len(seen)
