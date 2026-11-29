# WHAT: Shared test setup ("fixtures") that pytest hands to any test asking for it by name.
# WHY:  Every test gets a fresh app and an empty in-memory database, so tests never affect each other.

import pytest

from app import create_app
from app.extensions import db
from config import TestingConfig


@pytest.fixture
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        yield app  # the test runs here; code below is cleanup
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()  # fake browser: calls routes without flask run


def _login_headers(client, username, role):
    body = {"username": username, "password": "secret123", "role": role}
    client.post("/api/auth/register", json=body)
    res = client.post("/api/auth/login", json={"username": username, "password": "secret123"})
    return {"Authorization": f"Bearer {res.get_json()['access_token']}"}


@pytest.fixture
def annotator_headers(client):
    return _login_headers(client, "anna", "annotator")


@pytest.fixture
def reviewer_headers(client):
    return _login_headers(client, "rita", "reviewer")
