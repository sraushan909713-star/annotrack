# WHAT: Tests for adding and listing scenes inside a batch.
# WHY:  Covers the "done batch" business rule and that deleting a batch removes its scenes.

import pytest

from app.extensions import db
from app.models import Scene


@pytest.fixture
def batch_id(client, reviewer_headers):
    body = {"name": "City Rain", "scenario": "urban"}
    return client.post("/api/batches", json=body, headers=reviewer_headers).get_json()["id"]


def test_annotator_adds_scene(client, annotator_headers, batch_id):
    res = client.post(f"/api/batches/{batch_id}/scenes", json={"scene_ref": "cam1_0001"}, headers=annotator_headers)
    assert res.status_code == 201
    assert res.get_json()["status"] == "pending"
    assert res.get_json()["batch_id"] == batch_id


def test_add_scene_without_token_returns_401(client, batch_id):
    res = client.post(f"/api/batches/{batch_id}/scenes", json={"scene_ref": "cam1_0001"})
    assert res.status_code == 401


def test_add_scene_to_missing_batch_returns_404(client, annotator_headers):
    res = client.post("/api/batches/999/scenes", json={"scene_ref": "cam1_0001"}, headers=annotator_headers)
    assert res.status_code == 404


def test_add_scene_to_done_batch_returns_409(client, reviewer_headers, annotator_headers, batch_id):
    client.patch(f"/api/batches/{batch_id}", json={"status": "done"}, headers=reviewer_headers)
    res = client.post(f"/api/batches/{batch_id}/scenes", json={"scene_ref": "cam1_0001"}, headers=annotator_headers)
    assert res.status_code == 409


def test_scene_without_ref_returns_400(client, annotator_headers, batch_id):
    res = client.post(f"/api/batches/{batch_id}/scenes", json={}, headers=annotator_headers)
    assert res.status_code == 400


def test_list_scenes_with_status_filter(client, annotator_headers, batch_id):
    url = f"/api/batches/{batch_id}/scenes"
    client.post(url, json={"scene_ref": "a"}, headers=annotator_headers)
    client.post(url, json={"scene_ref": "b", "status": "annotated"}, headers=annotator_headers)
    assert len(client.get(url, headers=annotator_headers).get_json()) == 2
    assert len(client.get(f"{url}?status=annotated", headers=annotator_headers).get_json()) == 1
    assert client.get(f"{url}?status=nope", headers=annotator_headers).status_code == 400


def test_deleting_batch_deletes_its_scenes(client, reviewer_headers, annotator_headers, batch_id):
    client.post(f"/api/batches/{batch_id}/scenes", json={"scene_ref": "a"}, headers=annotator_headers)
    client.delete(f"/api/batches/{batch_id}", headers=reviewer_headers)
    assert db.session.scalar(db.select(db.func.count()).select_from(Scene)) == 0  # cascade worked
