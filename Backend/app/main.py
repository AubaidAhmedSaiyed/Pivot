import os
import logging
import time

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import engine, get_db
from pydantic import BaseModel, field_validator
from sqlglot import tokenize
from sqlglot.tokens import TokenType

from services.schema_analysis import analyze_schema
from ml.model_predictor import (
    ComplexityModelError,
    get_model_metrics,
    predict_complexity_details,
)
from schemas.schema_response import SchemaAnalysisResponse
from services.sql_generator import generate_postgresql_sql
from services.readiness_engine import assess_migration_readiness
from services.metrics_service import get_platform_metrics, record_request_metric
from services.ai_migration_reviewer import review_migration
from services.schema_diff import diff_schemas
from schemas.schema_response import SchemaDiffResponse
from services.schema_parser import parse_schema

from routers.auth import router as auth_router
from routers.projects import router as projects_router
from routers.migrations import router as migrations_router
from routers.admin import router as admin_router

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Pivot API",
    description="AI-Powered Database Schema Migration",
    version="1.0.0",
    telemetry={
        "tracing": False,
        "metrics": False,
        "logs": False,
        "auto_configure": False,
    },
)

frontend_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
)
allowed_frontend_origins = [
    origin.strip()
    for origin in frontend_origins.split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_timing_middleware(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - started) * 1000.0
    record_request_metric(duration_ms, response.status_code)
    response.headers["X-Process-Time-Ms"] = f"{duration_ms:.2f}"
    return response


app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(migrations_router)
app.include_router(admin_router)

@app.get("/")
def root():
    return {
        "message":"Pivot Backend is running"
    }

@app.get("/health")
def health_check():
    return{
        "status" : "healthy"
    }

@app.get("/health/db")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return{
            "status" : "healthy",
            "database" : "connected"
        }

    except Exception as exc:
        logger.warning(
            "Database health check failed (%s)",
            type(exc).__name__,
        )
        return{
            "status" : "unhealthy",
            "database" : "disconnected",
            "error" : "Database connection is unavailable."
        }

def _validate_schema_sql(value: str, dialect: str) -> str:
    value = value.strip()

    if not value:
        raise ValueError("SQL must not be empty.")

    depth = 0
    previous_token_type = None
    for token in tokenize(value, read=dialect):
        if token.token_type == TokenType.L_PAREN:
            depth += 1
        elif token.token_type == TokenType.R_PAREN:
            if previous_token_type == TokenType.COMMA:
                raise ValueError("SQL contains a trailing comma.")
            depth -= 1
            if depth < 0:
                raise ValueError("SQL contains unbalanced parentheses.")
        previous_token_type = token.token_type

    if depth:
        raise ValueError("SQL contains unbalanced parentheses.")

    tables = parse_schema(value, dialect=dialect).get("tables", [])
    if not tables or any(not table.get("columns") for table in tables):
        raise ValueError(
            "SQL must contain valid CREATE TABLE statements with columns."
        )

    return value

class SchemaRequest(BaseModel):
    sql: str

    @field_validator("sql")
    @classmethod
    def validate_sql(cls, value: str) -> str:
        return _validate_schema_sql(value, "mysql")

class SchemaDiffRequest(BaseModel):
    source_sql: str
    target_sql: str

    @field_validator("source_sql")
    @classmethod
    def validate_source_sql(cls, value: str) -> str:
        return _validate_schema_sql(value, "mysql")

    @field_validator("target_sql")
    @classmethod
    def validate_target_sql(cls, value: str) -> str:
        return _validate_schema_sql(value, "postgres")

@app.post(
    "/api/schema/analyze",
    response_model=SchemaAnalysisResponse
)
def analyze_schema_endpoint(request: SchemaRequest):
    return analyze_schema(request.sql)

@app.post(
    "/api/schema/diff",
    response_model=SchemaDiffResponse
)
def schema_diff_endpoint(request: SchemaDiffRequest):
    source_schema = parse_schema(
        request.source_sql,
        dialect="mysql"
    )

    target_schema = parse_schema(
        request.target_sql,
        dialect="postgres"
    )

    return diff_schemas(
        source_schema,
        target_schema
    )

@app.get("/api/ml/metrics")
def ml_model_metrics():
    return get_model_metrics()


@app.get("/api/metrics")
def platform_metrics(db: Session = Depends(get_db)):
    return get_platform_metrics(db)


@app.post("/api/ml/predict-complexity")
def predict_schema_complexity(request: SchemaRequest):
    """
    Predict migration complexity using the trained ML model.
    """

    try:
        details = predict_complexity_details(request.sql)
    except ComplexityModelError as exc:
        raise HTTPException(
            status_code=503,
            detail="Complexity prediction is currently unavailable.",
        ) from exc

    return {
        "complexity": details["complexity"],
        "risk_level": details["risk_level"],
        "confidence": details["confidence"],
        "probabilities": details["probabilities"],
        "estimated_effort_minutes": details["estimated_effort_minutes"],
        "estimated_effort_hours": details["estimated_effort_hours"],
        "success_probability": details["success_probability"],
    }


@app.post("/api/migration/generate-sql")
def generate_migration_sql(request: SchemaRequest):
    analyzed_schema = analyze_schema(request.sql)
    migration_result = generate_postgresql_sql(analyzed_schema)
    try:
        ml_details = predict_complexity_details(request.sql)
    except ComplexityModelError as exc:
        raise HTTPException(
            status_code=503,
            detail="Complexity prediction is currently unavailable.",
        ) from exc

    migration_result["readiness"] = assess_migration_readiness(
        analysis_result=analyzed_schema,
        migration_result=migration_result,
        ml_details=ml_details,
    )

    return {
        "analysis": analyzed_schema,
        "migration": migration_result,
        "ml_prediction": {
            "complexity": ml_details["complexity"],
            "risk_level": ml_details["risk_level"],
            "confidence": ml_details["confidence"],
            "probabilities": ml_details["probabilities"],
            "estimated_effort_minutes": ml_details["estimated_effort_minutes"],
            "estimated_effort_hours": ml_details["estimated_effort_hours"],
            "success_probability": ml_details["success_probability"],
        },
    }

@app.post("/api/migration/review")
def review_migration_endpoint(request: SchemaRequest):
    analyzed_schema = analyze_schema(request.sql)
    migration_result = generate_postgresql_sql(analyzed_schema)

    review = review_migration(
        analyzed_schema,
        migration_result
    )

    return {
        "analysis": analyzed_schema,
        "migration": migration_result,
        "review": review
    }
