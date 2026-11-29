# WHAT: Tests for register, login and /me.
# WHY:  Auth guards every other endpoint, so it must never silently break.

NEW_USER = {"username": "ravi", "password": "secret123"}


def test_register_returns_201_without_password(client):
    res = client.post("/api/auth/register", json=NEW_USER)
    body = res.get_json()
    assert res.status_code == 201
    assert body["username"] == "ravi"
    assert body["role"] == "annotator"  # default role
    assert "password" not in body  # load_only at work
    assert "password_hash" not in body


def test_register_duplicate_username_returns_409(client):
    client.post("/api/auth/register", json=NEW_USER)
    res = client.post("/api/auth/register", json=NEW_USER)
    assert res.status_code == 409


def test_register_short_password_returns_400(client):
    res = client.post("/api/auth/register", json={"username": "ravi", "password": "123"})
    assert res.status_code == 400
    assert "password" in res.get_json()["details"]


def test_register_unknown_role_returns_400(client):
    res = client.post("/api/auth/register", json={**NEW_USER, "role": "admin"})
    assert res.status_code == 400


def test_login_returns_token(client):
    client.post("/api/auth/register", json=NEW_USER)
    res = client.post("/api/auth/login", json=NEW_USER)
    assert res.status_code == 200
    assert "access_token" in res.get_json()


def test_login_wrong_password_returns_401(client):
    client.post("/api/auth/register", json=NEW_USER)
    res = client.post("/api/auth/login", json={"username": "ravi", "password": "wrong-pass"})
    assert res.status_code == 401
    assert res.get_json()["error"] == "invalid username or password"


def test_login_unknown_user_gives_same_message(client):
    res = client.post("/api/auth/login", json={"username": "ghost", "password": "secret123"})
    assert res.status_code == 401
    assert res.get_json()["error"] == "invalid username or password"


def test_me_without_token_returns_401(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 401


def test_me_with_token_returns_user(client, reviewer_headers):
    res = client.get("/api/auth/me", headers=reviewer_headers)
    assert res.status_code == 200
    assert res.get_json()["role"] == "reviewer"


def test_tampered_token_returns_401(client, annotator_headers):
    bad = {"Authorization": annotator_headers["Authorization"] + "x"}
    res = client.get("/api/auth/me", headers=bad)
    assert res.status_code == 401
