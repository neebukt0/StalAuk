import backend.app.routers.auction as auction


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


class FakeAsyncClient:
    def __init__(self, responses, **kwargs):
        self._responses = list(responses)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def get(self, *args, **kwargs):
        return self._responses.pop(0)


def register_and_login(client, email="user@example.com", username="user_1"):
    payload = {"email": email, "username": username, "password": "password123"}
    response = client.post("/users/register", json=payload)
    assert response.status_code == 201
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_login_and_me(client):
    register = client.post(
        "/users/register",
        json={"email": "a@example.com", "username": "alice", "password": "password123"},
    )
    assert register.status_code == 201
    token = register.json()["access_token"]

    login = client.post(
        "/users/login",
        json={"email": "a@example.com", "password": "password123"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]

    me = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "a@example.com"
    assert body["username"] == "alice"


def test_register_duplicate_and_invalid_login(client):
    register_and_login(client)

    duplicate = client.post(
        "/users/register",
        json={"email": "user@example.com", "username": "another", "password": "password123"},
    )
    assert duplicate.status_code == 409

    invalid = client.post(
        "/users/login",
        json={"email": "user@example.com", "password": "wrongpassword"},
    )
    assert invalid.status_code == 401


def test_item_search_marks_artefact(client):
    response = client.get("/auction/item", params={"name": "Prismatic"})
    assert response.status_code == 200
    assert response.json() == {
        "id": "9nd0",
        "name": "Prismatic Crystal RU",
        "icon": "/icons/artefact/electrophysical/9nd0.png",
        "color": "DEFAULT",
        "is_artefact": True,
    }


def test_lots_sorted_cached_and_history(client, monkeypatch):
    calls = {"count": 0}
    response = FakeResponse(
        200,
        {
            "total": 3,
            "lots": [
                {"buyoutPrice": 500, "startPrice": 0, "additional": {"qlt": 0}},
                {"buyoutPrice": 100, "startPrice": 0, "additional": {"qlt": 5}},
                {"buyoutPrice": 300, "startPrice": 0, "additional": {"qlt": 2}},
            ],
        },
    )

    class CountingClient(FakeAsyncClient):
        async def get(self, *args, **kwargs):
            calls["count"] += 1
            return await super().get(*args, **kwargs)

    monkeypatch.setattr(auction.httpx, "AsyncClient", lambda **kwargs: CountingClient([response], **kwargs))

    headers = register_and_login(client)
    first = client.get("/auction/lots", params={"name": "Prismatic", "region": "RU"}, headers=headers)
    assert first.status_code == 200
    body = first.json()
    assert body["total"] == 3
    assert [lot["buyoutPrice"] for lot in body["lots"]] == [100, 300, 500]

    monkeypatch.setattr(auction.httpx, "AsyncClient", lambda **kwargs: (_ for _ in ()).throw(AssertionError("cache miss")))
    second = client.get("/auction/lots", params={"name": "Prismatic", "region": "RU"}, headers=headers)
    assert second.status_code == 200
    assert calls["count"] == 1

    history = client.get("/auction/history", headers=headers)
    assert history.status_code == 200
    items = history.json()["items"]
    assert len(items) == 1
    assert items[0]["item_id"] == "9nd0"
    assert items[0]["region"] == "RU"


def test_lots_invalid_region(client):
    response = client.get("/auction/lots", params={"name": "Prismatic", "region": "NA"})
    assert response.status_code == 400
