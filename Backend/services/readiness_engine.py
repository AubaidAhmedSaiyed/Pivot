from typing import Any
import sqlglot


def validate_postgresql_sql(sql_script: str) -> dict[str, Any]:
    """
    Validate generated PostgreSQL DDL by parsing it with sqlglot's postgres dialect.
    """
    if not sql_script or not sql_script.strip():
        return {
            "sql_valid": False,
            "statement_count": 0,
            "validation_errors": ["Generated SQL is empty."],
        }

    try:
        expressions = sqlglot.parse(sql_script, read="postgres")
        valid_statements = [expr for expr in expressions if expr is not None]
        return {
            "sql_valid": len(valid_statements) > 0,
            "statement_count": len(valid_statements),
            "validation_errors": [],
        }
    except Exception as exc:
        return {
            "sql_valid": False,
            "statement_count": 0,
            "validation_errors": [str(exc)],
        }


def assess_migration_readiness(
    analysis_result: dict[str, Any],
    migration_result: dict[str, Any],
    ml_details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Compute enterprise-grade measurable migration readiness, compatibility,
    automation rate, AST validation, and DBA effort savings.
    """
    summary = analysis_result.get("summary", {})
    risk = analysis_result.get("risk", {})

    table_count = int(summary.get("table_count", 0))
    column_count = int(summary.get("column_count", 0))
    mapped_column_count = int(summary.get("mapped_column_count", 0))
    unsupported_column_count = int(summary.get("unsupported_column_count", 0))
    fk_count = int(summary.get("foreign_key_count", 0))
    index_count = int(summary.get("index_count", 0))
    constraint_count = int(summary.get("constraint_count", 0))
    trigger_count = int(summary.get("trigger_count", 0))
    unsupported_feature_count = int(summary.get("unsupported_feature_count", 0))
    unsigned_count = int(summary.get("unsigned_type_count", 0))

    generated_sql = migration_result.get("sql", "")
    sql_validation = validate_postgresql_sql(generated_sql)

    # 1. Compatibility score (0-100)
    total_columns = max(mapped_column_count + unsupported_column_count, 1)
    column_compat = (mapped_column_count / total_columns) * 100.0
    penalty = (
        unsupported_feature_count * 12.0
        + trigger_count * 6.0
        + unsigned_count * 1.5
        + (0.0 if sql_validation["sql_valid"] else 25.0)
    )
    compatibility_score = round(max(0.0, min(100.0, column_compat - penalty)), 2)

    # 2. Automation rate (0-100): automated objects vs manual-intervention objects
    automated_objects = (
        table_count + mapped_column_count + fk_count + index_count + constraint_count
    )
    manual_objects = trigger_count + unsupported_feature_count + unsupported_column_count
    total_objects = max(automated_objects + manual_objects, 1)
    automation_rate = round((automated_objects / total_objects) * 100.0, 2)

    # 3. Estimated DBA effort savings (minutes)
    estimated_manual_minutes = round(
        table_count * 8.0
        + column_count * 1.5
        + fk_count * 4.0
        + index_count * 2.0
        + constraint_count * 1.5
        + trigger_count * 15.0
        + unsupported_feature_count * 20.0
        + unsupported_column_count * 10.0,
        2,
    )
    residual_review_minutes = round(
        max(1.0, table_count * 0.5 + trigger_count * 8.0 + unsupported_feature_count * 10.0 + unsupported_column_count * 5.0),
        2,
    )
    estimated_time_saved_minutes = round(
        max(0.0, estimated_manual_minutes - residual_review_minutes),
        2,
    )
    time_saved_percent = round(
        (estimated_time_saved_minutes / estimated_manual_minutes * 100.0)
        if estimated_manual_minutes > 0
        else 0.0,
        2,
    )

    # 4. Readiness grade & deployment gate
    if not sql_validation["sql_valid"] or unsupported_column_count > 0:
        deployment_gate = "BLOCKED"
    elif (
        compatibility_score >= 85.0
        and risk.get("risk_level", "LOW") == "LOW"
        and trigger_count == 0
        and unsupported_feature_count == 0
    ):
        deployment_gate = "AUTO_APPROVE"
    else:
        deployment_gate = "REVIEW_REQUIRED"

    if compatibility_score >= 92.0 and sql_validation["sql_valid"]:
        readiness_grade = "A"
    elif compatibility_score >= 80.0:
        readiness_grade = "B"
    elif compatibility_score >= 65.0:
        readiness_grade = "C"
    elif compatibility_score >= 50.0:
        readiness_grade = "D"
    else:
        readiness_grade = "F"

    result = {
        "compatibility_score": compatibility_score,
        "automation_rate": automation_rate,
        "readiness_grade": readiness_grade,
        "deployment_gate": deployment_gate,
        "sql_validation": sql_validation,
        "effort_savings": {
            "estimated_manual_minutes": estimated_manual_minutes,
            "residual_review_minutes": residual_review_minutes,
            "estimated_time_saved_minutes": estimated_time_saved_minutes,
            "time_saved_percent": time_saved_percent,
        },
    }

    if ml_details:
        result["ml_confidence"] = ml_details.get("confidence")

    return result
