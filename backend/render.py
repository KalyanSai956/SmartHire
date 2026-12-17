"""Small, same-origin Render deployment. One Uvicorn worker."""

import os
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.admission import LimitWork
from backend.main import app

SITE = Path("/app/site")

if os.getenv("APP_ENV") == "production":
    required = (
        "SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY",
        "DATABASE_URL",
        "USAGE_SECRET",
    )
    missing = [name for name in required if not os.getenv(name, "").strip()]
    if missing:
        raise RuntimeError("Missing Render settings: " + ", ".join(missing))
    if len(os.environ["USAGE_SECRET"].encode()) < 32:
        raise RuntimeError("USAGE_SECRET needs at least 32 bytes")


app.add_middleware(LimitWork)


# The static mount handles unmatched URLs before FastAPI's slash redirect.
@app.get("/rewrite/", include_in_schema=False)
@app.get("/rewrite", include_in_schema=False)
@app.get("/history/", include_in_schema=False)
@app.get("/history", include_in_schema=False)
@app.get("/history/{run}/", include_in_schema=False)
@app.get("/history/{run}", include_in_schema=False)
@app.get("/privacy", include_in_schema=False)
@app.get("/terms", include_in_schema=False)
def spa():
    return FileResponse(SITE / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/", StaticFiles(directory=SITE, html=True), name="site")
