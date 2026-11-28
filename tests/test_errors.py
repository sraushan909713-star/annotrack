# WHAT: Tests for the "rare" error paths: expired tokens and unexpected crashes.
# WHY:  These paths almost never run by hand, so a test is the only way to know they work.

from datetime import timedelta

from flask_jwt_extended import create_access_token

from app.extensions import db


def test_expired_token_returns_401(client):
    token = create_access_token(identity="1", expires_delta=timedelta(seconds=-1))  # already expired
    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401
    assert res.get_json()["error"] == "token expired, please log in again"


def test_crash_returns_clean_500(client, annotator_headers, monkeypatch):
    def database_is_down(*args, **kwargs):
        raise RuntimeError("database connection lost")

    monkeypatch.setattr(db.session, "scalars", database_is_down)  # fake a DB failure
    res = client.get("/api/batches", headers=annotator_headers)
    assert res.status_code == 500
    assert res.get_json() == {"error": "internal server error"}  # no secret details leaked
