import logging
import os
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.store import pool

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET")


@dataclass(frozen=True)
class User:
    id: UUID
    email: str


def check_provider(payload):
    meta = payload.get("app_metadata") or {}
    allowed = {"email", "google"}
    providers = set(meta.get("providers") or [meta.get("provider")])
    methods = {item.get("method") for item in payload.get("amr", [])}
    if (
        meta.get("provider") not in allowed
        or not providers <= allowed
        or not (
            ("password" in methods and "email" in providers)
            or ("oauth" in methods and "google" in providers)
        )
        or methods - {"password", "oauth", "totp", "mfa/totp"}
    ):
        raise HTTPException(403, "Use email and password or Google.")


logger = logging.getLogger("ats_resume_scorer")

_bearer_scheme = HTTPBearer(auto_error=False)

_ASYMMETRIC_ALGS = ["ES256", "RS256"]

_jwks_client: jwt.PyJWKClient | None = None


def _get_jwks_client() -> jwt.PyJWKClient | None:
    global _jwks_client
    if _jwks_client is not None:
        return _jwks_client
    if not SUPABASE_URL:
        return None
    jwks_url = f"{SUPABASE_URL.rstrip('/')}/auth/v1/.well-known/jwks.json"
    _jwks_client = jwt.PyJWKClient(jwks_url, cache_keys=True, lifespan=3600)
    return _jwks_client


def _verify_token(token: str) -> dict:
    header = jwt.get_unverified_header(token)
    alg = header.get("alg")

    if alg in _ASYMMETRIC_ALGS:
        jwks_client = _get_jwks_client()
        if jwks_client is None:
            raise jwt.InvalidTokenError(
                "SUPABASE_URL not configured — cannot fetch JWKS to verify token"
            )
        signing_key = jwks_client.get_signing_key_from_jwt(token).key
        return jwt.decode(
            token,
            signing_key,
            algorithms=_ASYMMETRIC_ALGS,
            audience="authenticated",
            issuer=SUPABASE_URL + "/auth/v1",
            options={"require": ["exp", "sub", "session_id"]},
        )

    if alg == "HS256":
        if not SUPABASE_JWT_SECRET:
            raise jwt.InvalidTokenError(
                "HS256 token received but SUPABASE_JWT_SECRET is not configured"
            )
        return jwt.decode(
            token,
            SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
            issuer=SUPABASE_URL + "/auth/v1",
            options={"require": ["exp", "sub", "session_id"]},
        )

    raise jwt.InvalidTokenError(f"Unsupported JWT algorithm: {alg}")


_credentials = Depends(_bearer_scheme)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = _credentials,
) -> User:
    if creds is None or not creds.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization: Bearer <token> header",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not SUPABASE_URL:
        logger.error("SUPABASE_URL is missing — cannot verify tokens")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Auth not configured on the server",
        )

    try:
        payload = _verify_token(creds.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired — sign in again",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session is invalid. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.PyJWTError as exc:
        # PyJWKClient can raise network errors fetching JWKS; surface them as 401
        # so a misconfigured backend doesn't look like a 500 to the user.
        logger.warning(f"JWT verification failed: {exc}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session could not be verified. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    check_provider(payload)
    try:
        uid = UUID(payload["sub"])
        sid = UUID(payload["session_id"])
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(401, "Invalid session.")
    with pool().connection() as db:
        row = db.execute(
            """select u.email from auth.users u join auth.sessions s on s.user_id=u.id
            where u.id=%s and s.id=%s and u.email_confirmed_at is not null and u.deleted_at is null""",
            (uid, sid),
        ).fetchone()
    if not row or not row[0]:
        raise HTTPException(401, "Please sign in again.")
    return User(uid, row[0])
