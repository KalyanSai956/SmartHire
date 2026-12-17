import io
import json
import logging
import os
import time
import zipfile
from contextlib import contextmanager
from uuid import UUID, uuid4

import httpx
import psycopg
from fastapi import Depends, FastAPI, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from psycopg_pool import PoolTimeout
from pydantic import BaseModel

from backend import store
from backend.api.auth import SUPABASE_URL, get_current_user
from backend.pdf import LINK, render, render_report
from backend.services.resume_rewriter import optimizer
from backend.services.resume_rewriter import service as svc
from backend.services.resume_rewriter.extractor import (
    ResumeExtractionError,
    extract_document,
)
from backend.services.resume_rewriter.report import display_kind, refresh_report

app = FastAPI(title="RoleVellum")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("WEB_ORIGIN", "http://localhost:5173")],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
log = logging.getLogger("uvicorn.error")
auth = Depends(get_current_user)


@app.exception_handler(psycopg.Error)
async def database_error(request, exc):
    # Keep connection strings, SQL and account data out of the response.
    log.error(
        "database request failed route=%s type=%s sqlstate=%s",
        request.scope["route"].path,
        type(exc).__name__,
        exc.sqlstate,
    )
    temporary = isinstance(exc, (PoolTimeout, psycopg.OperationalError))
    return JSONResponse(
        {
            "detail": "Database connection unavailable. Please retry shortly."
            if temporary
            else "Database request failed. Please contact support."
        },
        status_code=503 if temporary else 500,
    )


@app.get("/api/health", include_in_schema=False)
def health():
    return {"status": "ok"}


@app.get("/api/usage")
def usage(user=auth):
    return store.quota(user)


@app.get("/api/history")
def history(user=auth):
    return [
        {**run, "previous_method": run["version"] != svc.report.VERSION}
        for run in store.history(user.id)
    ]


@app.get("/api/runs/{run}")
def result(run: UUID, user=auth):
    return refresh_report(store.read(user.id, run))


@app.get("/api/runs/{run}/report/pdf")
def ats_report(run: UUID, user=auth):
    data = refresh_report(store.read(user.id, run))
    return Response(
        render_report(data),
        media_type="application/pdf",
        headers={
            "Content-Disposition": "attachment; filename=rolevellum-ats-report.pdf",
            "Cache-Control": "private, no-store",
        },
    )


@app.delete("/api/runs/{run}")
def remove(run: UUID, user=auth):
    store.erase(user.id, run)


@app.get("/api/runs/{run}/pdf")
def download(run: UUID, original: bool = False, user=auth):
    data = store.read(user.id, run)
    if original:
        for b in data["blocks"]:
            b["current"] = b["text"]
    pdf, _ = render(data)
    return Response(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": "attachment; filename=resume.pdf",
            "Cache-Control": "no-store",
        },
    )


@app.delete("/api/account")
def delete_account(user=auth):
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    headers = {"apikey": key}
    if not key.startswith("sb_secret_"):
        headers["Authorization"] = "Bearer " + key
    store.erase(user.id)
    try:
        response = httpx.delete(
            f"{SUPABASE_URL}/auth/v1/admin/users/{user.id}",
            headers=headers,
            timeout=20,
        )
        response.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(
            502,
            "Stored documents removed. Account deletion could not be confirmed. Please retry.",
        )


@contextmanager
def timed_step(name):
    start = time.perf_counter()
    try:
        yield
    finally:
        log.info("step=%s duration_ms=%.2f", name, (time.perf_counter() - start) * 1000)


def stream(steps):
    def events():
        stage = start = None
        try:
            for event in steps:
                if start:
                    duration = (time.monotonic() - start) * 1000
                    event["completed"] = {"stage": stage, "ms": round(duration, 2)}
                    log.info(
                        "stage=%s duration_ms=%.2f",
                        stage,
                        duration,
                    )
                stage = event.get("stage")
                start = time.monotonic() if stage else None
                yield json.dumps(event) + "\n"
        except Exception as exc:  # noqa: BLE001 - sanitize errors after streaming headers
            log.warning("pipeline failed type=%s", type(exc).__name__)
            message = (
                exc.detail
                if isinstance(exc, HTTPException)
                else str(exc)
                if isinstance(exc, ResumeExtractionError)
                else "Run failed. Please try again."
            )
            yield json.dumps({"error": message}) + "\n"
        finally:
            steps.close()

    return StreamingResponse(
        events(),
        media_type="application/x-ndjson",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"},
    )


@app.post("/api/runs")
def start(file: UploadFile, jd: str = Form(...), user=auth):
    name = file.filename or ""
    raw = file.file.read(5 * 1024 * 1024 + 1)
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(413, "Maximum file size is 5 MB.")
    if not name.lower().endswith((".pdf", ".docx")) or not raw:
        raise HTTPException(422, "Upload a PDF or DOCX.")
    if not jd.strip() or len(jd) > 16000:
        raise HTTPException(422, "Enter a job description up to 16,000 characters.")

    def steps():
        yield {"stage": "Reading resume"}
        if name.lower().endswith(".docx"):
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if sum(i.file_size for i in z.infolist()) > 50000000:
                    raise HTTPException(422, "Expanded document too large.")
        doc = extract_document(raw, name)
        if len(doc.full_text()) > 60000 or len(doc.blocks) > 1500:
            raise HTTPException(422, "Document too long.")
        yield {"stage": "Parsing job"}
        data = svc.parse(doc, jd, name)
        yield {"stage": "Finding evidence"}
        run = uuid4()
        # Index and retrieve within this request. Only the prepared draft
        # needs to cross the database connection or survive a worker restart.
        with timed_step("index"):
            svc.index(data)
        with timed_step("retrieve"):
            data["evidence"] = svc.retrieve(data)
        for key in ("dense", "vectors", "idf"):
            data.pop(key, None)
        with timed_step("questions"):
            data["prompts"], prompts = svc.ask(data)
        with timed_step("save_draft"):
            store.create(user.id, run, data)
        yield {
            "id": str(run),
            "questions": prompts,
        }

    return stream(steps())


def scored(data):
    svc.hybrid.grammar(data)
    refresh_report(data)
    data["pages"] = render(data)[1]
    data["cuts"] = []
    if data["pages"] > 1:
        matched = set(data["after"]["matched"])
        eligible = [
            b
            for b in data["blocks"]
            if b["rewritable"]
            and display_kind(b) == "bullet"
            and b["current"]
            and not LINK.search(b["current"])
        ]
        eligible.sort(key=lambda b: len(set(svc.tokens(b["current"])) & matched))
        preview = {**data, "blocks": [dict(b) for b in data["blocks"]]}
        for b in eligible[:10]:
            if (
                sum(
                    x["section"] == b["section"]
                    and bool(x["current"])
                    and display_kind(x) == "bullet"
                    for x in preview["blocks"]
                )
                <= 1
            ):
                continue
            preview["blocks"][b["idx"]]["current"] = ""
            data["cuts"].append(b["idx"])
            if render(preview)[1] <= 1:
                break
    return data


@app.post("/api/runs/{run}/preview")
def preview(run: UUID, answers: dict[str, str], user=auth):
    data = store.read(user.id, run, False)
    data["questions"] = data.pop("prompts")
    facts = svc.answered(data, answers)
    options = svc.candidates(data, facts)
    return {
        key: options[key.split(":")[0]][0]
        for key, value in answers.items()
        if value.strip()
    }


@app.post("/api/runs/{run}")
def optimize(run: UUID, answers: dict[str, str], user=auth):
    data = store.read(user.id, run, False)
    data["questions"] = data.pop("prompts")
    facts = svc.answered(data, answers)

    def steps():
        yield {"stage": "Rewriting"}
        store.quota(user, run)
        try:
            choices = svc.candidates(data, facts)
            with timed_step("rewrite"):
                reply = svc.rewrite(data, choices)
            yield {"stage": "Checking"}
            svc.verify(data, choices, reply)
            optimizer.select(data, choices, facts)
            data["charged"] = svc.changed(data)
            for key in ("requirements", "questions", "evidence", "semantic_hits"):
                data.pop(key, None)
            yield {"stage": "Scoring"}
            scored(data)
            yield {"stage": "Recommendations"}
            svc.recommend(data)
            yield {"stage": "Saving"}
            store.save(user.id, run, data, finish=True)
        except BaseException:
            store.release(run)
            raise
        yield {"id": str(run), "result": data}

    return stream(steps())


class Changes(BaseModel):
    edits: dict[int, str]


@app.patch("/api/runs/{run}")
def edit(run: UUID, changes: Changes, user=auth):
    data = store.read(user.id, run)
    for i, text in changes.edits.items():
        if i < 0 or i >= len(data["blocks"]):
            raise HTTPException(422, "Unknown line.")
        b = data["blocks"][i]
        cut = not text and i in data["cuts"]
        if not cut and not svc.verified_edit(b, text, data["before"]["missing"]):
            raise HTTPException(
                422,
                "Only verified wording can be saved. Choose a version below or retain the original.",
            )
        b["current"] = text
    store.save(user.id, run, scored(data))
    return data
