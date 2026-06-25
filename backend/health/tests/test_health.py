def test_health_check_returns_ok(client):
    response = client.get("/api/health/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "backend"}


def test_health_check_rejects_unsupported_methods(client):
    response = client.post("/api/health/", HTTP_HOST="localhost")

    assert response.status_code == 405
