"""Validate RoleVellum's Supabase connection. Use --apply to install schema.sql."""

import argparse
import os
from pathlib import Path
from urllib.parse import urlsplit

import psycopg
from dotenv import load_dotenv
from psycopg.conninfo import conninfo_to_dict

HERE = Path(__file__).resolve().parent


def connect():
    load_dotenv(HERE.parent / ".env")
    url = os.getenv("DATABASE_URL")
    if not url:
        raise SystemExit(
            "Add DATABASE_URL to the root .env using Supabase Connect > Session pooler."
        )
    project = (urlsplit(os.getenv("SUPABASE_URL", "")).hostname or "").split(".")[0]
    try:
        params = conninfo_to_dict(url)
    except psycopg.Error:
        raise SystemExit(
            "Invalid connection URI. URL-encode the database password."
        ) from None
    host = params.get("host", "")
    if not project or not (
        (host == f"db.{project}.supabase.co" and params.get("user") == "postgres")
        or (
            host.endswith(".pooler.supabase.com")
            and params.get("user") == f"postgres.{project}"
        )
    ):
        raise SystemExit(
            "Check that the Supabase project and database user match the root SUPABASE_URL."
        )
    if params.get("port", "5432") != "5432" or params.get("dbname") != "postgres":
        raise SystemExit(
            "Use the Session pooler URI on port 5432 for the postgres database."
        )
    password = params.get("password", "")
    if not password or password in {
        "[YOUR-PASSWORD]",
        "[YOUR-DATABASE-PASSWORD]",
        "PASSWORD",
    }:
        raise SystemExit(
            "Replace the password placeholder locally with your URL-encoded database password."
        )
    return psycopg.connect(
        host=host,
        port=5432,
        user=params["user"],
        dbname="postgres",
        password=password,
        sslmode="require",
        connect_timeout=10,
        prepare_threshold=None,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Install backend/schema.sql in the configured project",
    )
    args = parser.parse_args()
    try:
        with connect() as db:
            if not args.apply:
                db.execute("set transaction read only")
            db.execute("set local lock_timeout='5s'")
            db.execute(
                "select u.id,u.email,u.email_confirmed_at,u.deleted_at,s.id from auth.users u join auth.sessions s on s.user_id=u.id limit 0"
            )
            print("Connected and verified access to auth.users and auth.sessions.")
            if args.apply:
                db.execute((HERE / "schema.sql").read_text(encoding="utf8"))
            for table, cols in [
                ("runs", "id,user_id,data,created,complete"),
                ("usage", "run,identity_key,account_key,month,expires"),
                ("spend", "day,reserved_usd"),
            ]:
                db.execute(
                    psycopg.sql.SQL("select {} from smarthire.{} limit 0").format(
                        psycopg.sql.SQL(",").join(
                            map(psycopg.sql.Identifier, cols.split(","))
                        ),
                        psycopg.sql.Identifier(table),
                    )
                )
            db.execute(
                "select pg_advisory_xact_lock(hashtextextended('smarthire-setup',0))"
            )
            tables = db.execute(
                """select table_name from information_schema.columns where table_schema='public' and column_name in ('user_id','owner_id') order by table_name"""
            ).fetchall()
            print(
                "Review legacy ownership in:",
                ", ".join(r[0] for r in tables) or "no matching tables",
            )
        print("RoleVellum database ready.")
    except psycopg.errors.UndefinedTable:
        raise SystemExit(
            "A required table is missing. Review backend/schema.sql and run with --apply."
        ) from None
    except psycopg.Error as exc:
        raise SystemExit(
            f"Database check failed ({type(exc).__name__}). Check project, network, grants and password. No changes committed."
        ) from None


if __name__ == "__main__":
    main()
