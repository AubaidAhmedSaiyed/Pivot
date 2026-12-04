from collections import deque
from threading import Lock
from typing import Any

from sqlalchemy.orm import Session

from ml.model_predictor import get_model_metrics
from models.migration_run import MigrationRun
from models.project import Project
from models.user import User

_TELEMETRY_LOCK = Lock()
_LATENCIES_MS: deque[float] = deque(maxlen=500)
_REQUEST_COUNT = 0
_ERROR_COUNT = 0


def record_request_metric(duration_ms: float, status_code: int) -> None:
    global _REQUEST_COUNT, _ERROR_COUNT
    with _TELEMETRY_LOCK:
        _REQUEST_COUNT += 1
        if status_code >= 500:
            _ERROR_COUNT += 1
        _LATENCIES_MS.append(round(duration_ms, 2))


def get_runtime_telemetry() -> dict[str, Any]:
    with _TELEMETRY_LOCK:
        latencies = sorted(_LATENCIES_MS)
        total = _REQUEST_COUNT
        errors = _ERROR_COUNT

    if not latencies:
        return {
            "total_requests": total,
            "server_error_count": errors,
            "error_rate_percent": 0.0,
            "avg_latency_ms": 0.0,
            "p95_latency_ms": 0.0,
        }

    p95_idx = min(len(latencies) - 1, int(0.95 * (len(latencies) - 1)))
    return {
        "total_requests": total,
        "server_error_count": errors,
        "error_rate_percent": round((errors / total) * 100.0, 2) if total else 0.0,
        "avg_latency_ms": round(sum(latencies) / len(latencies), 2),
        "p95_latency_ms": round(latencies[p95_idx], 2),
    }


def get_platform_metrics(db: Session) -> dict[str, Any]:
    total_users = db.query(User).count()
    total_projects = db.query(Project).count()
    runs = db.query(MigrationRun).all()

    total_runs = len(runs)
    completed_runs = [r for r in runs if r.status == "COMPLETED"]
    failed_runs = [r for r in runs if r.status == "FAILED"]

    complexity_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
    compat_scores: list[float] = []
    automation_rates: list[float] = []
    total_time_saved_minutes = 0.0
    sql_valid_count = 0

    for run in completed_runs:
        ml_pred = run.ml_prediction or {}
        comp = ml_pred.get("complexity")
        if comp in complexity_counts:
            complexity_counts[comp] += 1

        mig_res = run.migration_result or {}
        readiness = mig_res.get("readiness") or {}
        if "compatibility_score" in readiness:
            compat_scores.append(float(readiness["compatibility_score"]))
        if "automation_rate" in readiness:
            automation_rates.append(float(readiness["automation_rate"]))
        effort = readiness.get("effort_savings") or {}
        total_time_saved_minutes += float(effort.get("estimated_time_saved_minutes", 0.0))
        if (readiness.get("sql_validation") or {}).get("sql_valid"):
            sql_valid_count += 1

    completed_count = len(completed_runs)
    return {
        "platform": {
            "total_users": total_users,
            "total_projects": total_projects,
            "total_migration_runs": total_runs,
            "completed_runs": completed_count,
            "failed_runs": len(failed_runs),
            "success_rate_percent": round(
                (completed_count / total_runs) * 100.0, 2
            )
            if total_runs > 0
            else 100.0,
        },
        "migration_impact": {
            "complexity_distribution": complexity_counts,
            "avg_compatibility_score": round(
                sum(compat_scores) / len(compat_scores), 2
            )
            if compat_scores
            else None,
            "avg_automation_rate": round(
                sum(automation_rates) / len(automation_rates), 2
            )
            if automation_rates
            else None,
            "sql_ast_validation_pass_rate": round(
                (sql_valid_count / completed_count) * 100.0, 2
            )
            if completed_count > 0
            else None,
            "total_dba_minutes_saved": round(total_time_saved_minutes, 2),
            "total_dba_hours_saved": round(total_time_saved_minutes / 60.0, 2),
        },
        "runtime_telemetry": get_runtime_telemetry(),
        "ml_model": get_model_metrics(),
    }
