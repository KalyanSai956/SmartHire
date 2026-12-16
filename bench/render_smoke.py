"""Offline Render container smoke test with synthetic input and no external services."""

import io
import time
from pathlib import Path

from docx import Document

from backend import main
from backend.services.resume_rewriter import optimizer
from backend.services.resume_rewriter import service as svc


def run(size):
    start = time.monotonic()
    doc = Document()
    for line in [
        "Example Candidate",
        "test@example.org",
        "Skills",
        "Python, PostgreSQL, SQL, FastAPI",
        "Experience",
        "Example Inc | 2021 - 2025",
    ]:
        doc.add_paragraph(line)
    for i in range(size):
        doc.add_paragraph(
            [
                "I provided assistance with Python testing for users.",
                "I have developed REST APIs using FastAPI.",
                "I automated PostgreSQL data pipelines in order to validate financial records.",
                "I analyzed sales transactions using SQL and created reports.",
                "I contributed to the development of Python services for customers.",
            ][i % 5]
        )
    buf = io.BytesIO()
    doc.save(buf)
    jd = "Responsibilities\nBuild REST APIs and data pipelines. Maintain tests and SQL reporting.\nRequired skills\nPython, PostgreSQL, FastAPI, testing\nPreferred\nKubernetes and Docker"
    d = svc.parse(main.extract_document(buf.getvalue(), "demo.docx"), jd, "demo.docx")
    svc.index(d)
    assert "dense" in d
    d["evidence"] = svc.retrieve(d)
    d["questions"], _ = svc.ask(d)
    facts = svc.answered(d, {k: "120" for k in list(d["questions"])[:1]})
    choices = svc.candidates(d, facts)
    svc.verify(d, choices, svc.rewrite(d, choices))
    optimizer.select(d, choices, facts)
    main.scored(d)
    svc.recommend(d)
    assert "kubernetes" in d["after"]["missing"]
    assert main.render_report(d).startswith(b"%PDF")
    pdf, _ = main.render(d)
    assert main.extract_document(pdf, "demo.pdf").blocks
    print(
        size,
        d["before"]["score"],
        d["after"]["score"],
        d["compared"],
        round(time.monotonic() - start, 2),
        flush=True,
    )


if __name__ == "__main__":
    for count in (10, 10, 40):
        run(count)
    print("peak bytes", Path("/sys/fs/cgroup/memory.peak").read_text())
