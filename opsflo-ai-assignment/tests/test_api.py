def test_health(client):
    assert client.get("/health").json() == {
        "status": "ok", "database": "ok", "groq_configured": False,
    }


def test_swagger_lists_endpoints(client):
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/api/v1/complaints", "/api/v1/complaints/{complaint_id}",
            "/api/v1/tools/execute", "/health"} <= set(paths)
