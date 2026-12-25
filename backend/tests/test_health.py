def test_health_ok(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == "Luna AI"
    assert data["demo_mode"] is True
    assert data["auth_required"] is False
