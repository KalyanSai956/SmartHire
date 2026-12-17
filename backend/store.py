import hmac
import os
from datetime import datetime, timedelta
from decimal import Decimal
from functools import lru_cache
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

IST = ZoneInfo("Asia/Kolkata")


@lru_cache
def pool():
    return ConnectionPool(
        os.environ["DATABASE_URL"],
        open=True,
        min_size=1,
        max_size=3 if os.getenv("ROLE_PROFILE") == "render" else 12,
        # Render and the remote pooler can idle independently. Discard a
        # closed connection before it reaches the session or history query.
        check=ConnectionPool.check_connection,
        timeout=12,
        kwargs={"prepare_threshold": None, "connect_timeout": 8},
    )


def keys(user):
    secret = os.environ["USAGE_SECRET"].encode()
    if len(secret) < 32:
        raise RuntimeError("USAGE_SECRET too short")
    return tuple(
        hmac.digest(secret, s.encode(), "sha256").hex()
        for s in (user.email.lower().strip(), str(user.id))
    )


def quota(user, run=None, at=None):
    email, account = keys(user)
    with pool().connection() as db:
        # Lock both identifiers, always in the same order, including across workers.
        for key in sorted([email, account]):
            db.execute("select pg_advisory_xact_lock(hashtextextended(%s,0))", (key,))
        month = (at or datetime.now(IST)).astimezone(IST).date().replace(day=1)
        reset = (month + timedelta(days=32)).replace(day=1)
        n = db.execute(
            """select count(*) from smarthire.usage where month=%s
          and (identity_key=%s or account_key=%s) and (expires is null or expires>clock_timestamp())""",
            (month, email, account),
        ).fetchone()[0]
        if run:
            if n >= 2:
                raise HTTPException(429, "No optimizations left this month.")
            if not db.execute(
                """insert into smarthire.usage values (%s,%s,%s,%s,now()+interval '10 minutes')
              on conflict(run) do update set expires=excluded.expires,month=excluded.month,
              identity_key=excluded.identity_key where usage.expires<=now() returning run""",
                (run, email, account, month),
            ).fetchone():
                raise HTTPException(409, "Already completed.")
        return {"left": 2 - n, "reset": reset.isoformat()}


def release(run):
    with pool().connection() as db:
        db.execute(
            "delete from smarthire.usage where run=%s and expires is not null", (run,)
        )


def budget():
    limit = Decimal(os.environ["GROQ_DAILY_USD"])
    cost = Decimal(os.environ["GROQ_MAX_CALL_USD"])
    if not (cost.is_finite() and limit.is_finite() and 0 < cost <= limit):
        raise HTTPException(503, "Daily AI budget unavailable.")
    with pool().connection() as db:
        row = db.execute(
            """insert into smarthire.spend values ((now() at time zone 'Asia/Kolkata')::date,%s)
          on conflict(day) do update set reserved_usd=spend.reserved_usd+excluded.reserved_usd
          where spend.reserved_usd+excluded.reserved_usd<=%s returning day""",
            (cost, limit),
        ).fetchone()
        if not row:
            raise HTTPException(503, "Daily AI budget reached. Try again tomorrow.")


def create(uid, run, data):
    with pool().connection() as db:
        db.execute(
            "insert into smarthire.runs(id,user_id,data) values(%s,%s,%s)",
            (run, uid, Jsonb(data)),
        )


def read(uid, run, complete=True):
    with pool().connection() as db:
        row = db.execute(
            "select data from smarthire.runs where user_id=%s and id=%s and complete=%s",
            (uid, run, complete),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Run unavailable.")
        return row[0]


def save(uid, run, data, finish=False):
    with pool().connection() as db:
        if (
            finish
            and not db.execute(
                "update smarthire.usage set expires=null where run=%s and expires>now() returning run",
                (run,),
            ).fetchone()
        ):
            raise HTTPException(409, "Reservation expired.")
        if finish and data.get("charged") is False:
            db.execute("delete from smarthire.usage where run=%s", (run,))
        if not db.execute(
            "update smarthire.runs set complete=true,data=%s where id=%s and user_id=%s and complete=%s returning id",
            (Jsonb(data), run, uid, not finish),
        ).fetchone():
            raise HTTPException(404, "Run unavailable.")


def history(uid):
    with pool().connection() as db:
        return [
            {
                "id": r[0],
                "date": r[1],
                "name": r[2],
                "score": r[3],
                "before": r[4],
                "charged": r[5],
                "version": r[6],
            }
            for r in db.execute(
                """select id,created,data->>'name',data->'after'->'score',data->'before'->'score',data->'charged',data->'version' from smarthire.runs
        where user_id=%s and complete order by created desc""",
                (uid,),
            )
        ]


def erase(uid, run=None):
    with pool().connection() as db:
        if run:
            db.execute(
                "delete from smarthire.runs where user_id=%s and id=%s", (uid, run)
            )
            return
        from psycopg import sql

        for table in (
            "saved_jobs",
            "admin_users",
            "resume_chunks",
            "resume_documents",
            "user_llm_credentials",
            "llm_usage",
            "analyses",
            "profiles",
        ):
            if db.execute(
                "select 1 from information_schema.columns where table_schema='public' and table_name=%s and column_name='user_id'",
                (table,),
            ).fetchone():
                db.execute(
                    sql.SQL("delete from public.{} where user_id::text=%s").format(
                        sql.Identifier(table)
                    ),
                    (str(uid),),
                )
        db.execute("delete from smarthire.runs where user_id=%s", (uid,))
