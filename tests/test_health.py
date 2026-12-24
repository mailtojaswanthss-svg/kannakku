from app import app


def test_health_says_ok():
    response = app.test_client().get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"ok": True}
