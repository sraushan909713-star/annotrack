# WHAT: Checks the health endpoint and that our login fixtures produce tokens.
# WHY:  If these fail, the setup is broken, not the features.

def test_health_returns_ok(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "ok"}


def test_fixtures_give_tokens(annotator_headers, reviewer_headers):
    assert annotator_headers["Authorization"].startswith("Bearer ")
    assert reviewer_headers["Authorization"].startswith("Bearer ")
