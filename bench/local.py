"""Local-only integration fixture. Never imported by production."""

import io
import os
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from docx import Document


def setup():
    url = os.environ["TEST_DATABASE_URL"]
    parts = urlsplit(url)
    if (
        parts.hostname != "127.0.0.1"
        or parts.path != "/smarthire_test"
        or parts.query
        or parts.fragment
        or os.getenv("APP_ENV") == "production"
    ):
        raise RuntimeError("Requires a disposable localhost smarthire_test database")
    os.environ.update(
        DATABASE_URL=url, USAGE_SECRET="test" * 12, PYTHON_DOTENV_DISABLED="1"
    )
    from backend import store
    from backend.api.auth import User

    user = User(uuid4(), str(uuid4()) + "@example.org")
    with store.pool().connection() as db:
        if db.execute(
            "select current_database(),host(inet_server_addr())"
        ).fetchone() != ("smarthire_test", "127.0.0.1"):
            raise RuntimeError("Local test database only")
        db.execute(
            "create schema if not exists auth;create table if not exists auth.users(id uuid primary key)"
        )
        db.execute(Path("backend/schema.sql").read_text())
        db.execute("insert into auth.users values(%s)", (user.id,))
    return user


def resume():
    doc = Document()
    for line in [
        "Example Candidate",
        "https://example.org",
        "Experience",
        "Example Co | 2022 - 2024",
        "- I developed Python services for users",
        "- Utilized SQL to process records",
        "Certifications",
        "Example certificate",
    ]:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
