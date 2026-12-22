import config
import email_service


async def test_health_check(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


async def test_register_and_login(client):
    register = await client.post(
        "/api/auth/register",
        json={"email": "alice@example.com", "password": "StrongPass1", "username": "alice"},
    )
    assert register.status_code == 200, register.text
    assert register.json()["token"]

    login = await client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "StrongPass1"},
    )
    assert login.status_code == 200, login.text
    assert login.json()["email"] == "alice@example.com"


async def test_register_rejects_weak_password(client):
    response = await client.post(
        "/api/auth/register",
        json={"email": "weak@example.com", "password": "short", "username": "weakpw"},
    )
    assert response.status_code == 422


async def test_register_rejects_short_username(client):
    response = await client.post(
        "/api/auth/register",
        json={"email": "shortname@example.com", "password": "StrongPass1", "username": "ab"},
    )
    assert response.status_code == 422


async def test_change_password_rejects_weak_new_password(client, user_headers):
    response = await client.put(
        "/api/user/password",
        json={"current_password": "SuperSecret123", "new_password": "short"},
        headers=user_headers,
    )
    assert response.status_code == 422


async def test_register_duplicate_email_rejected(client):
    payload = {"email": "bob@example.com", "password": "StrongPass1", "username": "bob"}
    first = await client.post("/api/auth/register", json=payload)
    assert first.status_code == 200

    second = await client.post("/api/auth/register", json=payload)
    assert second.status_code == 409


async def test_register_duplicate_email_rejected_different_case(client):
    """Emails are normalized (stripped + lowercased), so a different case
    or surrounding whitespace must still be treated as the same account."""
    first = await client.post(
        "/api/auth/register",
        json={"email": "Test@example.com", "password": "StrongPass1", "username": "testuser"},
    )
    assert first.status_code == 200

    second = await client.post(
        "/api/auth/register",
        json={"email": " test@EXAMPLE.com ", "password": "StrongPass1", "username": "testuser2"},
    )
    assert second.status_code == 409


async def test_register_normalizes_email_for_login(client):
    register = await client.post(
        "/api/auth/register",
        json={"email": "Dana@Example.com", "password": "StrongPass1", "username": "dana"},
    )
    assert register.status_code == 200, register.text
    assert register.json()["email"] == "dana@example.com"

    login = await client.post(
        "/api/auth/login",
        json={"email": "dana@example.com", "password": "StrongPass1"},
    )
    assert login.status_code == 200, login.text


async def test_login_wrong_password_rejected(client):
    await client.post(
        "/api/auth/register",
        json={"email": "carol@example.com", "password": "StrongPass1", "username": "carol"},
    )
    login = await client.post(
        "/api/auth/login",
        json={"email": "carol@example.com", "password": "WrongPassword"},
    )
    assert login.status_code == 401


async def test_get_me_requires_token(client):
    response = await client.get("/api/auth/me")
    assert response.status_code == 401


async def test_get_me_with_token(client, user_headers):
    response = await client.get("/api/auth/me", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "reader@example.com"


async def test_legacy_sha256_password_is_migrated_to_bcrypt_on_login(client, fresh_db):
    """Users created before the bcrypt migration have a bare SHA256 hash.
    Login must still succeed for them, and the stored hash must be
    transparently upgraded to bcrypt so the weak hash doesn't linger."""
    import hashlib
    import uuid

    legacy_hash = hashlib.sha256("LegacyPass1".encode()).hexdigest()
    await fresh_db.users.insert_one(
        {
            "id": str(uuid.uuid4()),
            "email": "legacy@example.com",
            "username": "legacy",
            "is_admin": False,
            "password_hash": legacy_hash,
            "subscription_type": None,
            "subscription_end": None,
            "notifications_enabled": True,
            "language": "fr",
        }
    )

    login = await client.post(
        "/api/auth/login",
        json={"email": "legacy@example.com", "password": "LegacyPass1"},
    )
    assert login.status_code == 200, login.text

    updated = await fresh_db.users.find_one({"email": "legacy@example.com"})
    assert updated["password_hash"] != legacy_hash
    assert config.pwd_context.identify(updated["password_hash"]) == "bcrypt"


async def test_change_password_requires_correct_current_password(client, user_headers):
    response = await client.put(
        "/api/user/password",
        json={"current_password": "WrongPassword", "new_password": "NewStrongPass1"},
        headers=user_headers,
    )
    assert response.status_code == 400


async def test_update_profile_rejects_email_already_used_different_case(client, user_headers):
    """reader@example.com is taken by the user_headers fixture - trying to
    switch another account's email to a different-case match must fail."""
    await client.post(
        "/api/auth/register",
        json={"email": "other@example.com", "password": "StrongPass1", "username": "other"},
    )
    other_login = await client.post(
        "/api/auth/login",
        json={"email": "other@example.com", "password": "StrongPass1"},
    )
    other_headers = {"Authorization": f"Bearer {other_login.json()['token']}"}

    response = await client.put(
        "/api/user/profile",
        json={"email": "Reader@Example.com"},
        headers=other_headers,
    )
    assert response.status_code == 409


async def test_forgot_password_sends_the_reset_code_by_email(client, monkeypatch):
    import auth_utils

    await client.post(
        "/api/auth/register",
        json={"email": "resetme@example.com", "password": "StrongPass1", "username": "resetme"},
    )

    sent = []

    async def fake_send_email_async(to_email, subject, body_text):
        sent.append((to_email, subject, body_text))

    monkeypatch.setattr(email_service, "send_email_async", fake_send_email_async)

    response = await client.post("/api/auth/forgot-password", json={"email": "resetme@example.com"})
    assert response.status_code == 200

    assert len(sent) == 1
    to_email, subject, body_text = sent[0]
    assert to_email == "resetme@example.com"

    actual_code = auth_utils.password_reset_tokens["resetme@example.com"]["code"]
    assert actual_code in body_text
    # The code must never appear anywhere in the HTTP response itself -
    # only in the email - or anyone could reset any account by just
    # calling this endpoint.
    assert actual_code not in response.text


async def test_forgot_password_for_unknown_email_sends_no_email(client, monkeypatch):
    sent = []

    async def fake_send_email_async(to_email, subject, body_text):
        sent.append((to_email, subject, body_text))

    monkeypatch.setattr(email_service, "send_email_async", fake_send_email_async)

    response = await client.post("/api/auth/forgot-password", json={"email": "nobody-here@example.com"})
    assert response.status_code == 200
    assert sent == []


async def test_change_password_success_allows_login_with_new_password(client, user_headers):
    response = await client.put(
        "/api/user/password",
        json={"current_password": "SuperSecret123", "new_password": "NewStrongPass1"},
        headers=user_headers,
    )
    assert response.status_code == 200, response.text

    old_login = await client.post(
        "/api/auth/login",
        json={"email": "reader@example.com", "password": "SuperSecret123"},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/auth/login",
        json={"email": "reader@example.com", "password": "NewStrongPass1"},
    )
    assert new_login.status_code == 200
