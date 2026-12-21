def test_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["application"] == "VANTAGE API"
    assert data["version"] == "1.0.0"
    assert data["timestamp"].endswith("Z")


def test_system_status_db_up(client):
    r = client.get("/api/v1/system/status")
    assert r.status_code == 200
    data = r.json()
    assert data["application_status"] == "ok"
    assert data["api_status"] == "ok"
    assert data["database"] == {"status": "up", "connected": True}
    assert data["environment"] == "test"
    assert data["uptime_seconds"] >= 0.0


def test_system_status_reports_db_failure_accurately(tmp_path):
    from fastapi.testclient import TestClient

    from app.core.config import Settings
    from app.main import create_app

    bad_url = f"sqlite:///{(tmp_path / 'missing_dir' / 'db.sqlite').as_posix()}"
    bad_client = TestClient(
        create_app(Settings(_env_file=None, APP_ENV="test", DATABASE_URL=bad_url))
    )
    r = bad_client.get("/api/v1/system/status")
    assert r.status_code == 200  # app up, dependency down — reported, not hidden
    assert r.json()["database"] == {"status": "down", "connected": False}
    bad_client.close()


def test_version(client):
    r = client.get("/api/v1/system/version")
    assert r.status_code == 200
    data = r.json()
    assert data["application"] == "VANTAGE API"
    assert data["api_version"] == "v1"
    assert "build_id" in data


def test_capabilities(client):
    r = client.get("/api/v1/system/capabilities")
    assert r.status_code == 200
    caps = {c["name"]: c["status"] for c in r.json()["capabilities"]}
    assert caps["backend_infrastructure"] == "implemented"
    assert caps["predictive_analytics"] == "planned"


def test_request_id_generated_and_echoed(client):
    r = client.get("/api/v1/health")
    assert r.headers.get("x-request-id")
    r2 = client.get("/api/v1/health", headers={"X-Request-ID": "test-req-123"})
    assert r2.headers.get("x-request-id") == "test-req-123"


def test_security_headers_present(client):
    r = client.get("/api/v1/health")
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"


def test_unknown_route_standard_error_envelope(client):
    r = client.get("/api/v1/does-not-exist")
    assert r.status_code == 404
    data = r.json()
    assert data["success"] is False
    assert data["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert data["request_id"]


def test_openapi_and_docs_available_in_test_env(client):
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/docs").status_code == 200


def test_docs_disabled_when_configured(tmp_path):
    from fastapi.testclient import TestClient

    from app.core.config import Settings
    from app.main import create_app

    c = TestClient(
        create_app(
            Settings(
                _env_file=None,
                APP_ENV="test",
                ENABLE_DOCS=False,
                DATABASE_URL=f"sqlite:///{(tmp_path / 'd.db').as_posix()}",
            )
        )
    )
    assert c.get("/docs").status_code == 404
    assert c.get("/openapi.json").status_code == 404
    assert c.get("/api/v1/health").status_code == 200
    c.close()


def test_request_size_limit(tmp_path):
    from fastapi.testclient import TestClient

    from app.core.config import Settings
    from app.main import create_app

    c = TestClient(
        create_app(
            Settings(
                _env_file=None,
                APP_ENV="test",
                MAX_REQUEST_SIZE_BYTES=10,
                DATABASE_URL=f"sqlite:///{(tmp_path / 's.db').as_posix()}",
            )
        )
    )
    r = c.request("GET", "/api/v1/health", content=b"x" * 100)
    assert r.status_code == 413
    assert r.json()["error"]["code"] == "REQUEST_TOO_LARGE"
    c.close()
