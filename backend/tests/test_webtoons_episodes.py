async def create_webtoon(client, admin_headers, **overrides):
    payload = {
        "title": "Le Royaume de Kush",
        "author": "Amara Diallo",
        "genre": "Action",
        "description": "Une epopee africaine.",
        "status": "completed",
    }
    payload.update(overrides)
    response = await client.post("/api/admin/webtoons", json=payload, headers=admin_headers)
    assert response.status_code == 200, response.text
    return response.json()


async def create_episode(client, admin_headers, webtoon_id, **overrides):
    payload = {
        "webtoon_id": webtoon_id,
        "number": 1,
        "title": "Episode 1",
        "pages": ["page1_base64", "page2_base64"],
        "is_free": False,
    }
    payload.update(overrides)
    response = await client.post("/api/admin/episodes", json=payload, headers=admin_headers)
    assert response.status_code == 200, response.text
    return response.json()


async def test_webtoon_crud_requires_admin(client, user_headers):
    payload = {"title": "x", "author": "x", "genre": "x", "description": "x"}
    anonymous = await client.post("/api/admin/webtoons", json=payload)
    assert anonymous.status_code == 401

    as_user = await client.post("/api/admin/webtoons", json=payload, headers=user_headers)
    assert as_user.status_code == 403


async def test_episode_listing_does_not_leak_pages(client, admin_headers):
    """Regression test: GET /webtoons/{id}/episodes used to return the full
    `pages` array (the paid content itself) with no auth or premium check."""
    webtoon = await create_webtoon(client, admin_headers)
    await create_episode(client, admin_headers, webtoon["id"], is_free=False)

    response = await client.get(f"/api/webtoons/{webtoon['id']}/episodes")
    assert response.status_code == 200
    episodes = response.json()
    assert len(episodes) == 1
    assert episodes[0]["pages"] == []
    # page_count must still reflect the real number of pages so admin UIs
    # can show it without the listing leaking the page content itself.
    assert episodes[0]["page_count"] == 2


async def test_recent_episodes_does_not_leak_pages(client, admin_headers):
    webtoon = await create_webtoon(client, admin_headers)
    await create_episode(client, admin_headers, webtoon["id"], number=1, is_free=False)

    response = await client.get("/api/episodes/recent")
    assert response.status_code == 200
    episodes = response.json()
    assert len(episodes) == 1
    assert episodes[0]["pages"] == []
    assert episodes[0]["webtoon_title"] == webtoon["title"]


async def test_premium_episode_requires_auth(client, admin_headers, user_headers):
    webtoon = await create_webtoon(client, admin_headers)
    episode = await create_episode(client, admin_headers, webtoon["id"], is_free=False)

    anonymous = await client.get(f"/api/episodes/{episode['id']}")
    assert anonymous.status_code == 401

    as_user_without_subscription = await client.get(
        f"/api/episodes/{episode['id']}", headers=user_headers
    )
    assert as_user_without_subscription.status_code == 403


async def test_free_episode_accessible_without_auth(client, admin_headers):
    webtoon = await create_webtoon(client, admin_headers)
    episode = await create_episode(client, admin_headers, webtoon["id"], number=1, is_free=True)

    response = await client.get(f"/api/episodes/{episode['id']}")
    assert response.status_code == 200
    assert response.json()["pages"] == ["page1_base64", "page2_base64"]


async def test_webtoon_views_increment_on_each_fetch(client, admin_headers):
    """Regression test: GET /webtoons/{id} never incremented `views`, so
    every webtoon's view count stayed stuck at its initial value forever,
    making the admin panel's "vues" column look permanently broken."""
    webtoon = await create_webtoon(client, admin_headers)
    assert webtoon["views"] == 0

    first = await client.get(f"/api/webtoons/{webtoon['id']}")
    assert first.status_code == 200
    assert first.json()["views"] == 1

    second = await client.get(f"/api/webtoons/{webtoon['id']}")
    assert second.status_code == 200
    assert second.json()["views"] == 2


async def test_webtoon_views_deduped_per_logged_in_user(client, admin_headers, user_headers):
    """Regression test: a logged-in user re-opening the same webtoon used
    to inflate `views` on every single request."""
    webtoon = await create_webtoon(client, admin_headers)

    first = await client.get(f"/api/webtoons/{webtoon['id']}", headers=user_headers)
    assert first.json()["views"] == 1

    second = await client.get(f"/api/webtoons/{webtoon['id']}", headers=user_headers)
    assert second.json()["views"] == 1  # same user, same webtoon - no change

    # A different (anonymous) viewer still counts.
    third = await client.get(f"/api/webtoons/{webtoon['id']}")
    assert third.json()["views"] == 2


async def test_episode_includes_book_purchase_fields_from_webtoon(client, admin_headers):
    """The buy-the-book card in the reader needs the webtoon's purchase
    link/button text/cover, so GET /episodes/{id} must carry them even
    though they live on the webtoon document, not the episode."""
    webtoon = await create_webtoon(
        client,
        admin_headers,
        cover_image="https://example.com/cover.jpg",
        book_purchase_url="https://toomcomics.com/boutique/le-royaume-de-kush",
        book_purchase_button_text="Acheter le tome 1",
    )
    episode = await create_episode(client, admin_headers, webtoon["id"], number=1, is_free=True)

    response = await client.get(f"/api/episodes/{episode['id']}")
    assert response.status_code == 200
    body = response.json()
    assert body["webtoon_cover_image"] == "https://example.com/cover.jpg"
    assert body["book_purchase_url"] == "https://toomcomics.com/boutique/le-royaume-de-kush"
    assert body["book_purchase_button_text"] == "Acheter le tome 1"


async def test_episode_omits_book_purchase_fields_when_not_set(client, admin_headers):
    webtoon = await create_webtoon(client, admin_headers)
    episode = await create_episode(client, admin_headers, webtoon["id"], number=1, is_free=True)

    response = await client.get(f"/api/episodes/{episode['id']}")
    assert response.status_code == 200
    body = response.json()
    assert body["book_purchase_url"] is None
    assert body["book_purchase_button_text"] is None


async def test_book_link_click_increments_counter_without_auth(client, admin_headers):
    webtoon = await create_webtoon(client, admin_headers)
    assert webtoon["book_link_clicks"] == 0

    first = await client.post(f"/api/webtoons/{webtoon['id']}/book-link-click")
    assert first.status_code == 200

    second = await client.post(f"/api/webtoons/{webtoon['id']}/book-link-click")
    assert second.status_code == 200

    updated = await client.get(f"/api/webtoons/{webtoon['id']}")
    assert updated.json()["book_link_clicks"] == 2
