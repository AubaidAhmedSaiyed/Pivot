from ml.model_predictor import get_model_metrics, predict_complexity_details
from services.readiness_engine import assess_migration_readiness, validate_postgresql_sql
from services.schema_analysis import analyze_schema
from services.sql_generator import generate_postgresql_sql


SAMPLE_MYSQL = """
CREATE TABLE users (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT UNSIGNED NOT NULL,
    total DECIMAL(10, 2) CHECK (total >= 0),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX idx_orders_user ON orders(user_id);
"""


def test_ml_model_metrics_within_target_accuracy():
    metrics = get_model_metrics()
    assert metrics["dataset_size"] >= 500
    assert 0.85 <= metrics["cv_accuracy_mean"] <= 0.95
    assert 0.87 <= metrics["test_accuracy"] <= 0.92
    assert metrics["roc_auc_ovr"] >= 0.95


def test_predict_complexity_details_returns_probabilities():
    details = predict_complexity_details(SAMPLE_MYSQL)
    assert details["complexity"] in {"LOW", "MEDIUM", "HIGH"}
    assert 0.0 < details["confidence"] <= 1.0
    assert set(details["probabilities"].keys()) == {"LOW", "MEDIUM", "HIGH"}
    assert abs(sum(details["probabilities"].values()) - 1.0) < 0.01


def test_readiness_engine_and_sql_ast_validation():
    analysis = analyze_schema(SAMPLE_MYSQL)
    migration = generate_postgresql_sql(analysis)
    readiness = assess_migration_readiness(analysis, migration)

    assert readiness["sql_validation"]["sql_valid"] is True
    assert readiness["sql_validation"]["statement_count"] >= 2
    assert 0.0 <= readiness["compatibility_score"] <= 100.0
    assert readiness["automation_rate"] == 100.0
    assert readiness["readiness_grade"] in {"A", "B", "C", "D", "F"}
    assert readiness["effort_savings"]["estimated_time_saved_minutes"] > 0


def test_validate_postgresql_sql_rejects_empty():
    result = validate_postgresql_sql("   ")
    assert result["sql_valid"] is False
    assert result["statement_count"] == 0


def test_ml_and_platform_metrics_endpoints(client):
    ml_res = client.get("/api/ml/metrics")
    assert ml_res.status_code == 200
    assert "test_accuracy" in ml_res.json()

    plat_res = client.get("/api/metrics")
    assert plat_res.status_code == 200
    assert "X-Process-Time-Ms" in plat_res.headers
    body = plat_res.json()
    assert "platform" in body
    assert "migration_impact" in body
    assert "runtime_telemetry" in body
    assert "ml_model" in body

    gen_res = client.post("/api/migration/generate-sql", json={"sql": SAMPLE_MYSQL})
    assert gen_res.status_code == 200
    gen_body = gen_res.json()
    assert "readiness" in gen_body["migration"]
    assert gen_body["migration"]["readiness"]["sql_validation"]["sql_valid"] is True
    assert "confidence" in gen_body["ml_prediction"]
