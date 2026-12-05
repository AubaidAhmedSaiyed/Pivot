from fastapi.testclient import TestClient
from opentelemetry import _logs, metrics, trace

from app.database import engine
from app.main import app


EXPECTED_OPENAPI_PATHS = {
    "/",
    "/health",
    "/health/db",
    "/api/schema/analyze",
    "/api/schema/diff",
    "/api/ml/predict-complexity",
    "/api/migration/generate-sql",
    "/api/migration/review",
    "/api/auth/register",
    "/api/auth/login",
    "/api/projects",
    "/api/projects/{project_id}",
    "/api/projects/{project_id}/migrations",
    "/api/projects/{project_id}/migrations/{migration_id}",
    "/api/projects/{project_id}/migrations/{migration_id}/report",
}


def test_native_telemetry_stays_disabled_when_providers_exist(monkeypatch):
    monkeypatch.setattr(trace, "get_tracer_provider", lambda: object())
    monkeypatch.setattr(metrics, "get_meter_provider", lambda: object())
    monkeypatch.setattr(_logs, "get_logger_provider", lambda: object())

    assert app._native_telemetry.enabled() is False


def test_docs_and_openapi_do_not_require_a_database_connection(monkeypatch):
    def fail_if_database_is_used(*args, **kwargs):
        raise AssertionError("Docs and OpenAPI must not connect to the database.")

    monkeypatch.setattr(engine, "connect", fail_if_database_is_used)

    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        assert client.get("/health").status_code == 200
        assert client.get("/docs").status_code == 200
        assert client.get("/redoc").status_code == 200

        response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert EXPECTED_OPENAPI_PATHS <= schema["paths"].keys()

    operation_ids = [
        operation["operationId"]
        for path_item in schema["paths"].values()
        for operation in path_item.values()
        if isinstance(operation, dict) and "operationId" in operation
    ]
    assert len(operation_ids) == len(set(operation_ids))
