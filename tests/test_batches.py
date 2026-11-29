# WHAT: Tests for batch CRUD, including who is allowed to do what.
# WHY:  Proves the 401/403 security rules and the 400/409 input rules keep working.

import pytest

BATCH = {"name": "Night Highway", "scenario": "highway", "target_scenes": 50}


@pytest.fixture
def batch(client, reviewer_headers):
    res = client.post("/api/batches", json=BATCH, headers=reviewer_headers)
    return res.get_json()


def test_list_batches_without_token_returns_401(client):
    assert client.get("/api/batches").status_code == 401


def test_annotator_can_list_batches(client, annotator_headers, batch):
    res = client.get("/api/batches", headers=annotator_headers)
    assert res.status_code == 200
    assert len(res.get_json()) == 1


def test_annotator_cannot_create_batch(client, annotator_headers):
    res = client.post("/api/batches", json=BATCH, headers=annotator_headers)
    assert res.status_code == 403


def test_reviewer_creates_batch_with_defaults(client, reviewer_headers):
    res = client.post("/api/batches", json=BATCH, headers=reviewer_headers)
    assert res.status_code == 201
    assert res.get_json()["status"] == "open"


def test_duplicate_batch_name_returns_409(client, reviewer_headers, batch):
    res = client.post("/api/batches", json=BATCH, headers=reviewer_headers)
    assert res.status_code == 409


@pytest.mark.parametrize("bad_body", [
    {"scenario": "highway"},                                      # name missing
    {"name": "X", "scenario": "highway", "target_scenes": -1},    # negative
    {"name": "X", "scenario": "highway", "target_scenes": True},  # bool is not an int
    {"name": "X", "scenario": "highway", "status": "archived"},   # unknown status
    {"name": "X", "scenario": "highway", "color": "red"},         # unknown field
])
def test_invalid_batch_returns_400(client, reviewer_headers, bad_body):
    res = client.post("/api/batches", json=bad_body, headers=reviewer_headers)
    assert res.status_code == 400


def test_get_missing_batch_returns_404(client, annotator_headers):
    res = client.get("/api/batches/999", headers=annotator_headers)
    assert res.status_code == 404
    assert res.get_json()["error"] == "batch not found"


def test_filter_by_status(client, annotator_headers, batch):
    assert len(client.get("/api/batches?status=open", headers=annotator_headers).get_json()) == 1
    assert len(client.get("/api/batches?status=done", headers=annotator_headers).get_json()) == 0
    assert client.get("/api/batches?status=nope", headers=annotator_headers).status_code == 400


def test_reviewer_patches_only_sent_fields(client, reviewer_headers, batch):
    res = client.patch(f"/api/batches/{batch['id']}", json={"status": "in_review"}, headers=reviewer_headers)
    assert res.status_code == 200
    assert res.get_json()["status"] == "in_review"
    assert res.get_json()["name"] == "Night Highway"  # untouched


def test_reviewer_deletes_batch(client, reviewer_headers, batch):
    res = client.delete(f"/api/batches/{batch['id']}", headers=reviewer_headers)
    assert res.status_code == 204
    assert client.get(f"/api/batches/{batch['id']}", headers=reviewer_headers).status_code == 404


def test_get_batch_returns_batch(client, annotator_headers, batch):
    res = client.get(f"/api/batches/{batch['id']}", headers=annotator_headers)
    assert res.status_code == 200
    assert res.get_json()["name"] == "Night Highway"


def test_patch_to_existing_name_returns_409(client, reviewer_headers, batch):
    client.post("/api/batches", json={"name": "Day Rain", "scenario": "urban"}, headers=reviewer_headers)
    res = client.patch(f"/api/batches/{batch['id']}", json={"name": "Day Rain"}, headers=reviewer_headers)
    assert res.status_code == 409


def test_annotator_with_bad_body_gets_403_not_400(client, annotator_headers):
    res = client.post("/api/batches", json={}, headers=annotator_headers)
    assert res.status_code == 403  # permission is checked before the body
