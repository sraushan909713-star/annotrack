# WHAT: Tests for the endpoint that hands out presigned S3 upload links.
# WHY:  Proves the link is built for the right scene and file, without touching real AWS.

import pytest


@pytest.fixture
def s3_settings(app, monkeypatch):
    # fake keys: boto3 signs URLs locally, so no real AWS call happens
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIATESTKEY")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test-secret")
    app.config["S3_BUCKET"] = "test-bucket"


@pytest.fixture
def scene_ids(client, reviewer_headers, annotator_headers):
    batch = client.post("/api/batches", json={"name": "Upload Batch", "scenario": "highway"}, headers=reviewer_headers)
    batch_id = batch.get_json()["id"]
    scene = client.post(f"/api/batches/{batch_id}/scenes", json={"scene_ref": "cam1_0001"}, headers=annotator_headers)
    return batch_id, scene.get_json()["id"]


@pytest.fixture
def scene_url(scene_ids):
    batch_id, scene_id = scene_ids
    return f"/api/batches/{batch_id}/scenes/{scene_id}/upload-url"


def test_upload_url_returns_signed_link(client, annotator_headers, s3_settings, scene_url):
    body = {"filename": "drive.mp4", "content_type": "video/mp4"}
    res = client.post(scene_url, json=body, headers=annotator_headers)
    data = res.get_json()
    assert res.status_code == 200
    assert data["key"].startswith("batches/") and data["key"].endswith("-drive.mp4")
    assert "test-bucket" in data["upload_url"]
    assert "X-Amz-Signature=" in data["upload_url"]
    assert data["expires_in"] == 300


def test_upload_url_cleans_dangerous_filename(client, annotator_headers, s3_settings, scene_url):
    body = {"filename": "../../etc/passwd.jpg", "content_type": "image/jpeg"}
    res = client.post(scene_url, json=body, headers=annotator_headers)
    assert ".." not in res.get_json()["key"]


def test_upload_url_for_scene_in_other_batch_returns_404(client, annotator_headers, s3_settings, scene_ids):
    # the scene exists, but under a different batch id
    wrong_url = f"/api/batches/999/scenes/{scene_ids[1]}/upload-url"
    res = client.post(wrong_url, json={"filename": "a.jpg", "content_type": "image/jpeg"}, headers=annotator_headers)
    assert res.status_code == 404


def test_upload_url_rejects_unknown_file_type(client, annotator_headers, scene_url):
    res = client.post(scene_url, json={"filename": "virus.exe", "content_type": "application/x-msdownload"}, headers=annotator_headers)
    assert res.status_code == 400


def test_upload_url_without_token_returns_401(client, scene_url):
    res = client.post(scene_url, json={"filename": "a.jpg", "content_type": "image/jpeg"})
    assert res.status_code == 401
