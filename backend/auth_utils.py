"""Password hashing, JWT issuance, and the auth dependencies shared by
every router (`get_current_user`, `require_admin`)."""
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple

import jwt
from fastapi import Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials

import config
from models import User

# Store password reset tokens (in production, use Redis or database).
# Mutated in place everywhere it's used, so re-exporting the name is safe.
password_reset_tokens = {}

# Access tokens are short-lived; refresh tokens (stored hashed in
# `config.db.refresh_tokens`, revocable, rotated on every use) are what
# keeps the user signed in beyond that without re-entering credentials.
ACCESS_TOKEN_LIFETIME = timedelta(minutes=30)
REFRESH_TOKEN_LIFETIME = timedelta(days=30)
# Admin sessions are higher-value and, combined with the admin panel's own
# 3-hour client-side idle timeout, there's no reason the underlying
# credential should outlive a single working day even if kept continuously
# active - unlike a regular user's 30-day "stay signed in" expectation.
ADMIN_REFRESH_TOKEN_LIFETIME = timedelta(hours=12)

# The admin panel (browser) authenticates via HttpOnly cookies instead of a
# JS-readable Bearer token, so an XSS can't read the session out of
# localStorage. The mobile app keeps using the Authorization header
# unchanged (see get_current_user/require_admin below, which accept
# either). Access cookie is scoped to the whole API (every admin-only
# route needs it); the refresh cookie is scoped to the admin login/
# refresh/logout endpoints only, since nothing else ever reads it.
ADMIN_ACCESS_COOKIE = "admin_access_token"
ADMIN_REFRESH_COOKIE = "admin_refresh_token"


def set_admin_auth_cookies(response: Response, request: Request, access_token: str, refresh_token: str) -> None:
    # Secure requires HTTPS; locally and in tests the request arrives over
    # plain http, so hardcoding Secure=True would silently stop the browser
    # (or httpx's cookie jar in tests) from ever sending the cookie back.
    # Render terminates TLS and forwards X-Forwarded-Proto, which uvicorn is
    # launched with --proxy-headers to honor, so this is True in production.
    secure = request.url.scheme == "https"
    response.set_cookie(
        ADMIN_ACCESS_COOKIE, access_token,
        httponly=True, secure=secure, samesite="strict",
        max_age=int(ACCESS_TOKEN_LIFETIME.total_seconds()), path="/api",
    )
    response.set_cookie(
        ADMIN_REFRESH_COOKIE, refresh_token,
        httponly=True, secure=secure, samesite="strict",
        max_age=int(REFRESH_TOKEN_LIFETIME.total_seconds()), path="/api/admin",
    )


def clear_admin_auth_cookies(response: Response) -> None:
    response.delete_cookie(ADMIN_ACCESS_COOKIE, path="/api")
    response.delete_cookie(ADMIN_REFRESH_COOKIE, path="/api/admin")


def hash_password(password: str) -> str:
    return config.pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return config.pwd_context.verify(password, password_hash)


async def verify_and_migrate_password(password: str, user: dict) -> bool:
    """Verify a password against a user's stored hash, transparently
    upgrading legacy unsalted SHA256 hashes to bcrypt on successful login."""
    if not config.pwd_context.verify(password, user["password_hash"]):
        return False
    if config.pwd_context.needs_update(user["password_hash"]):
        await config.db.users.update_one(
            {"id": user["id"]},
            {"$set": {"password_hash": hash_password(password)}}
        )
    return True


def create_token(user_id: str, email: str, is_admin: bool = False) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "is_admin": is_admin,
        "exp": datetime.utcnow() + ACCESS_TOKEN_LIFETIME
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)


def _hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode()).hexdigest()


async def create_refresh_token(user_id: str, is_admin: bool = False) -> str:
    """Issue a new opaque refresh token and store only its hash, so a
    database leak doesn't hand out directly usable tokens."""
    raw_token = secrets.token_urlsafe(48)
    lifetime = ADMIN_REFRESH_TOKEN_LIFETIME if is_admin else REFRESH_TOKEN_LIFETIME
    await config.db.refresh_tokens.insert_one({
        "token_hash": _hash_refresh_token(raw_token),
        "user_id": user_id,
        "created_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + lifetime,
    })
    return raw_token


async def issue_tokens(user_id: str, email: str, is_admin: bool = False) -> Tuple[str, str]:
    """Issue a fresh (access_token, refresh_token) pair for a user.

    is_admin controls the refresh token's lifetime too (see
    ADMIN_REFRESH_TOKEN_LIFETIME) - rotate_refresh_token below passes the
    stored user's own is_admin flag, so an admin's session stays short-lived
    across rotations too, not just on the initial login.
    """
    access_token = create_token(user_id, email, is_admin)
    refresh_token = await create_refresh_token(user_id, is_admin)
    return access_token, refresh_token


async def rotate_refresh_token(raw_token: str) -> Optional[Tuple[str, str]]:
    """Validate a refresh token and exchange it for a new access+refresh
    pair, deleting the old one. Rotating on every use limits the replay
    window if a refresh token is ever stolen."""
    token_hash = _hash_refresh_token(raw_token)
    stored = await config.db.refresh_tokens.find_one({"token_hash": token_hash})
    if not stored or stored["expires_at"] < datetime.utcnow():
        return None
    await config.db.refresh_tokens.delete_one({"token_hash": token_hash})

    user = await config.db.users.find_one({"id": stored["user_id"]})
    if not user:
        return None
    return await issue_tokens(user["id"], user["email"], user.get("is_admin", False))


async def revoke_refresh_token(raw_token: str) -> None:
    await config.db.refresh_tokens.delete_one({"token_hash": _hash_refresh_token(raw_token)})


def _extract_access_token(request: Request, credentials: Optional[HTTPAuthorizationCredentials]) -> Optional[str]:
    """The mobile app sends `Authorization: Bearer <token>`; the admin
    panel instead relies on the HttpOnly admin_access_token cookie, which
    carries the identical JWT and is checked here as a fallback."""
    if credentials:
        return credentials.credentials
    return request.cookies.get(ADMIN_ACCESS_COOKIE)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(config.security),
):
    token = _extract_access_token(request, credentials)
    if not token:
        return None
    try:
        payload = jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
        user = await config.db.users.find_one({"id": payload["user_id"]})
        if user:
            return User(**user)
    except Exception:
        pass
    return None


async def require_admin(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(config.security),
):
    token = _extract_access_token(request, credentials)
    if not token:
        raise HTTPException(status_code=401, detail="Non authentifié")
    try:
        payload = jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
        user = await config.db.users.find_one({"id": payload["user_id"]})
        if user and user.get("is_admin"):
            return User(**user)
    except Exception:
        pass
    raise HTTPException(status_code=403, detail="Accès administrateur requis")
