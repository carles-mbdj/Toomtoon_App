import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient

import config
import server as server_module

# Every router/helper module does `import config` and reads `config.db` at
# call time (never `from config import db`), so patching it in this one
# place is enough to isolate every test from a real MongoDB.


@pytest_asyncio.fixture(autouse=True)
async def fresh_db(monkeypatch):
    """Give every test an isolated in-memory MongoDB so tests never touch
    a real database and never leak state between each other."""
    mock_client = AsyncMongoMockClient()
    mock_db = mock_client["toomtoon_test"]
    # Mirrors the unique index server.py creates on startup (which never
    # runs in tests, since the ASGI transport below doesn't trigger
    # lifespan events) so the DuplicateKeyError safety net is exercised too.
    await mock_db.users.create_index("email", unique=True)
    monkeypatch.setattr(config, "db", mock_db)
    # The rate limiter's in-memory storage is process-global, not per-test,
    # so reset it too or login/register calls in one test could exhaust the
    # budget for the next one.
    config.limiter.reset()
    yield mock_db


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=server_module.app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def admin_token(client):
    """The admin panel now authenticates via an HttpOnly cookie instead of
    a token in the response body (see routers/admin.py) - pull the same
    JWT out of the cookie jar so every existing test exercising the
    Authorization-header path (shared with the mobile app) keeps working
    unchanged."""
    response = await client.post(
        "/api/admin/login",
        json={"email": config.ADMIN_EMAIL, "password": config.ADMIN_PASSWORD},
    )
    assert response.status_code == 200, response.text
    token = response.cookies.get("admin_access_token")
    assert token, "admin login did not set the admin_access_token cookie"
    # This fixture's contract is "hand back a bearer token" - without this,
    # the cookie would linger on the shared `client` and silently
    # authenticate later requests in the same test that meant to be
    # anonymous (e.g. "GET as a logged-out visitor").
    client.cookies.clear()
    return token


@pytest_asyncio.fixture
async def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest_asyncio.fixture
async def user_token(client):
    response = await client.post(
        "/api/auth/register",
        json={"email": "reader@example.com", "password": "SuperSecret123", "username": "reader"},
    )
    assert response.status_code == 200, response.text
    return response.json()["token"]


@pytest_asyncio.fixture
async def user_headers(user_token):
    return {"Authorization": f"Bearer {user_token}"}
