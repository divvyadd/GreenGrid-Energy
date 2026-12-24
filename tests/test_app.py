from app import create_app


def test_health_endpoint_is_healthy_by_default(monkeypatch):
    monkeypatch.delenv("SIMULATE_FAILURE", raising=False)
    client = create_app().test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"
    assert response.get_json()["version"] == "v1.0.0"


def test_facility_data_is_correct():
    response = create_app().test_client().get("/api/facilities")

    assert response.status_code == 200
    assert response.get_json() == [
        {"id": "coimbatore", "name": "Coimbatore Solar Park", "generation_kw": 480, "target_kw": 500, "status": "Operational"},
        {"id": "madurai", "name": "Madurai Solar Park", "generation_kw": 210, "target_kw": 350, "status": "Warning"},
        {"id": "tirunelveli", "name": "Tirunelveli Solar Park", "generation_kw": 0, "target_kw": 400, "status": "Offline"},
    ]


def test_total_generation_is_690_kw():
    response = create_app().test_client().get("/api/summary")

    assert response.status_code == 200
    assert response.get_json()["total_generation_kw"] == 690
    assert response.get_json()["total_facilities"] == 3
    assert response.get_json()["offline_facilities"] == 1


def test_simulated_failure_returns_503(monkeypatch):
    monkeypatch.setenv("SIMULATE_FAILURE", "true")
    client = create_app().test_client()

    response = client.get("/health")

    assert response.status_code == 503
    assert response.get_json()["status"] == "unhealthy"
    assert response.get_json()["healthy"] is False


def test_metrics_endpoint_exposes_prometheus_metrics():
    response = create_app().test_client().get("/metrics")

    assert response.status_code == 200
    assert b"greengrid_generation_kw 690.0" in response.data
    assert b"greengrid_http_requests_total" in response.data