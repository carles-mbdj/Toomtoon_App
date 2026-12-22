"""Sweep every endpoint gated behind `Depends(require_admin)` and confirm
it rejects both an unauthenticated call (401) and a call from a regular,
non-admin user (403). Each entry supplies a schema-valid placeholder body
(and any required query params) purely so the request clears FastAPI's
body/query validation and actually reaches the `require_admin` dependency
- the referenced ids don't need to exist, since auth must be checked
before any lookup happens.

If a new admin-only route is added without appearing here, it is not
covered by this regression sweep - add it to ADMIN_ENDPOINTS.
"""
import pytest

# (method, path, json_body, query_params)
ADMIN_ENDPOINTS = [
    ("POST", "/api/admin/upload", {"image": "x", "folder": "covers"}, None),
    ("GET", "/api/admin/stats", None, None),
    ("GET", "/api/admin/users", None, None),
    ("DELETE", "/api/admin/users/does-not-exist", None, None),
    ("PUT", "/api/admin/users/does-not-exist/subscription", None, {"plan": "free"}),
    ("POST", "/api/seed", None, None),
    ("GET", "/api/admin/comments", None, None),
    ("POST", "/api/admin/articles", {"title": "t", "content": "c"}, None),
    ("PUT", "/api/admin/articles/does-not-exist", {"title": "t", "content": "c"}, None),
    ("DELETE", "/api/admin/articles/does-not-exist", None, None),
    ("POST", "/api/payments/pi_fake/test-confirm", None, None),
    ("POST", "/api/payments/pi_fake/refund", {}, None),
    ("GET", "/api/admin/subscription-plans", None, None),
    ("POST", "/api/admin/subscription-plans", {"id": "p1", "name": "n", "duration_days": 30, "prices": {"EUR": 100}}, None),
    ("PUT", "/api/admin/subscription-plans/does-not-exist", {}, None),
    ("DELETE", "/api/admin/subscription-plans/does-not-exist", None, None),
    ("GET", "/api/admin/payments", None, None),
    ("GET", "/api/admin/subscriptions", None, None),
    ("POST", "/api/admin/genres", {"name": "g"}, None),
    ("PUT", "/api/admin/genres/does-not-exist", {"name": "g"}, None),
    ("DELETE", "/api/admin/genres/does-not-exist", None, None),
    ("POST", "/api/admin/webtoons", {"title": "t", "author": "a", "genre": "g", "description": "d"}, None),
    ("PUT", "/api/admin/webtoons/does-not-exist", {}, None),
    ("DELETE", "/api/admin/webtoons/does-not-exist", None, None),
    ("POST", "/api/admin/episodes", {"webtoon_id": "x", "number": 1, "title": "t"}, None),
    ("PUT", "/api/admin/episodes/does-not-exist", {}, None),
    ("DELETE", "/api/admin/episodes/does-not-exist", None, None),
    ("PUT", "/api/admin/webtoons/does-not-exist/cover", {"cover_image": "http://x"}, None),
    ("PUT", "/api/admin/episodes/does-not-exist/pages", {"pages": []}, None),
    ("POST", "/api/admin/episodes/does-not-exist/pages/add", {"page_image": "http://x"}, None),
]


@pytest.mark.parametrize("method,path,body,params", ADMIN_ENDPOINTS)
async def test_admin_endpoint_rejects_anonymous(client, method, path, body, params):
    response = await client.request(method, path, json=body, params=params)
    assert response.status_code == 401, f"{method} {path} -> {response.status_code} (expected 401 with no token)"


@pytest.mark.parametrize("method,path,body,params", ADMIN_ENDPOINTS)
async def test_admin_endpoint_rejects_non_admin_user(client, user_headers, method, path, body, params):
    response = await client.request(method, path, json=body, params=params, headers=user_headers)
    assert response.status_code == 403, f"{method} {path} -> {response.status_code} (expected 403 with a non-admin token)"
