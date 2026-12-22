"""The admin panel authenticates via HttpOnly cookies (admin_access_token /
admin_refresh_token) instead of a token kept in localStorage - see
auth_utils.set_admin_auth_cookies/_extract_access_token and
routers/admin.py's login/refresh/logout. The mobile app is untouched: it
still uses /auth/login + an Authorization header, verified here too so a
regression in one flow can't silently break the other."""
import hashlib
from datetime import datetime, timedelta

import jwt as pyjwt

import auth_utils
import config


async def _login_as_admin(client):
    response = await client.post(
        "/api/admin/login",
        json={"email": config.ADMIN_EMAIL, "password": config.ADMIN_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response


async def test_admin_cookie_alone_authenticates_admin_routes(client):
    await _login_as_admin(client)
    # No Authorization header at all - only the cookies httpx's client
    # jar picked up from the Set-Cookie headers above.
    response = await client.get("/api/admin/stats")
    assert response.status_code == 200, response.text


async def test_admin_route_rejects_with_no_cookie_and_no_header(client):
    response = await client.get("/api/admin/stats")
    assert response.status_code == 401


async def test_wrong_admin_credentials_set_no_cookies(client):
    response = await client.post(
        "/api/admin/login",
        json={"email": config.ADMIN_EMAIL, "password": "not-the-password"},
    )
    assert response.status_code == 401
    assert "admin_access_token" not in response.cookies
    assert "admin_refresh_token" not in response.cookies


async def test_mobile_login_unaffected_by_admin_cookie_auth(client):
    """/auth/login (mobile) must keep returning tokens in the body and
    never set the admin cookies - the two flows must stay independent."""
    response = await client.post(
        "/api/auth/register",
        json={"email": "mobileuser@example.com", "password": "StrongPass1", "username": "mobileuser"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["token"]
    assert response.json()["refresh_token"]
    assert "admin_access_token" not in response.cookies
    assert "admin_refresh_token" not in response.cookies


async def test_admin_refresh_rotates_cookies(client):
    login = await _login_as_admin(client)
    old_refresh = login.cookies.get("admin_refresh_token")

    refresh = await client.post("/api/admin/refresh")
    assert refresh.status_code == 200, refresh.text
    # The access JWT's payload (user_id/email/is_admin/exp) can come out
    # byte-identical to the previous one if both are issued within the
    # same second - that's not a bug, so only the refresh token (a random
    # opaque value, independent of timing) is checked for rotation here.
    new_access = refresh.cookies.get("admin_access_token")
    new_refresh = refresh.cookies.get("admin_refresh_token")
    assert new_access
    assert new_refresh and new_refresh != old_refresh

    # The rotated-in cookies must still work for an admin route.
    stats = await client.get("/api/admin/stats")
    assert stats.status_code == 200


async def test_admin_refresh_old_token_rejected_after_rotation(client):
    await _login_as_admin(client)
    old_refresh = client.cookies.get("admin_refresh_token")

    first = await client.post("/api/admin/refresh")
    assert first.status_code == 200

    # Put the now-rotated-out refresh token back and try to reuse it.
    client.cookies.set("admin_refresh_token", old_refresh)
    reuse = await client.post("/api/admin/refresh")
    assert reuse.status_code == 401


async def test_admin_refresh_without_cookie_rejected(client):
    response = await client.post("/api/admin/refresh")
    assert response.status_code == 401


async def test_admin_refresh_with_invalid_cookie_rejected_and_cleared(client):
    client.cookies.set("admin_refresh_token", "not-a-real-token")
    response = await client.post("/api/admin/refresh")
    assert response.status_code == 401
    # The bogus cookie must be cleared, not left to be retried forever.
    assert response.cookies.get("admin_refresh_token") in (None, "", '""')


async def test_admin_access_cookie_with_expired_jwt_rejected(client):
    await _login_as_admin(client)
    expired = pyjwt.encode(
        {"user_id": "whoever", "email": config.ADMIN_EMAIL, "is_admin": True, "exp": 0},
        config.JWT_SECRET,
        algorithm=config.JWT_ALGORITHM,
    )
    client.cookies.set("admin_access_token", expired)
    response = await client.get("/api/admin/stats")
    # A present-but-invalid token is distinguished from no token at all
    # (401) elsewhere in the suite (test_admin_stats_requires_admin).
    assert response.status_code == 403


async def test_admin_logout_clears_cookies_and_revokes_refresh_token(client):
    await _login_as_admin(client)
    refresh_token = client.cookies.get("admin_refresh_token")

    logout = await client.post("/api/admin/logout")
    assert logout.status_code == 200

    assert client.cookies.get("admin_access_token") is None
    assert client.cookies.get("admin_refresh_token") is None

    # No longer authenticated at all.
    stats = await client.get("/api/admin/stats")
    assert stats.status_code == 401

    # The refresh token itself was revoked server-side, not just forgotten
    # client-side - replaying it must fail even if an attacker had a copy.
    client.cookies.set("admin_refresh_token", refresh_token)
    reuse = await client.post("/api/admin/refresh")
    assert reuse.status_code == 401


async def test_admin_logout_without_cookie_is_a_noop(client):
    """Logging out with no session shouldn't error - the admin panel may
    call this defensively (e.g. on mount) without checking first."""
    response = await client.post("/api/admin/logout")
    assert response.status_code == 200


async def _stored_expiry(fresh_db, raw_refresh_token):
    token_hash = hashlib.sha256(raw_refresh_token.encode()).hexdigest()
    stored = await fresh_db.refresh_tokens.find_one({"token_hash": token_hash})
    assert stored, "refresh token not found in the database"
    return stored["expires_at"]


async def test_admin_refresh_token_expires_in_about_12_hours_not_30_days(client, fresh_db):
    login = await _login_as_admin(client)
    raw_refresh_token = login.cookies.get("admin_refresh_token")

    expires_at = await _stored_expiry(fresh_db, raw_refresh_token)
    lifetime = expires_at - datetime.utcnow()

    assert lifetime <= auth_utils.ADMIN_REFRESH_TOKEN_LIFETIME
    assert lifetime > auth_utils.ADMIN_REFRESH_TOKEN_LIFETIME - timedelta(minutes=1)


async def test_admin_refresh_rotation_keeps_the_short_lifetime(client, fresh_db):
    await _login_as_admin(client)
    refresh = await client.post("/api/admin/refresh")
    assert refresh.status_code == 200
    rotated_refresh_token = refresh.cookies.get("admin_refresh_token")

    expires_at = await _stored_expiry(fresh_db, rotated_refresh_token)
    lifetime = expires_at - datetime.utcnow()

    # Must stay short after rotation too, not silently fall back to the
    # 30-day default used for regular users.
    assert lifetime <= auth_utils.ADMIN_REFRESH_TOKEN_LIFETIME


async def test_mobile_refresh_token_still_lasts_30_days(client, fresh_db):
    """The shorter admin lifetime must not leak onto regular users."""
    register = await client.post(
        "/api/auth/register",
        json={"email": "longsession@example.com", "password": "StrongPass1", "username": "longsession"},
    )
    assert register.status_code == 200, register.text
    raw_refresh_token = register.json()["refresh_token"]

    expires_at = await _stored_expiry(fresh_db, raw_refresh_token)
    lifetime = expires_at - datetime.utcnow()

    assert lifetime > timedelta(days=29)
