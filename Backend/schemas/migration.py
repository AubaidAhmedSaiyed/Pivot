from pydantic import BaseModel, Field, field_validator
from schemas.schema_response import SchemaAnalysisResponse


class MigrationCreateRequest(BaseModel):
    source_sql: str = Field(min_length=1)

    @field_validator("source_sql")
    @classmethod
    def validate_source_sql(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Source SQL cannot be empty.")

        return value


class MLPredictionResponse(BaseModel):
    complexity: str
    risk_level: str | None = None
    confidence: float | None = None
    probabilities: dict[str, float] | None = None
    estimated_effort_minutes: float | None = None
    estimated_effort_hours: float | None = None
    success_probability: float | None = None


class MigrationTransformationResponse(BaseModel):
    type: str
    table: str | None = None
    column: str | None = None
    source: str | None = None
    target: str | None = None
    rule: str | None = None
    action: str | None = None


class MigrationResultResponse(BaseModel):
    target_database: str
    sql: str
    transformations: list[MigrationTransformationResponse]
    warnings: list[str]
    readiness: dict | None = None


class AIReviewIssueResponse(BaseModel):
    type: str
    severity: str
    explanation: str
    recommendation: str


class AIReviewResponse(BaseModel):
    summary: str
    issues: list[AIReviewIssueResponse] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    error: str | None = None
    source: str | None = None
    status: str | None = None


class MigrationDecisionResponse(BaseModel):
    type: str
    table: str | None = None
    column: str | None = None
    source: str | None = None
    target: str | None = None
    rule: str | None = None
    action: str | None = None


class MigrationReviewResponse(BaseModel):
    summary: str
    overall_assessment: str
    issues: list[dict] = Field(default_factory=list)
    migration_decisions: list[MigrationDecisionResponse] = Field(
        default_factory=list
    )
    manual_review_required: bool
    recommendations: list[str] = Field(default_factory=list)
    ai_review: AIReviewResponse


class MigrationRunResponse(BaseModel):
    id: int
    project_id: int
    status: str
    source_sql: str
    analysis_result: SchemaAnalysisResponse | None = None
    migration_result: MigrationResultResponse | None = None
    ml_prediction: MLPredictionResponse | None = None
    ai_review: MigrationReviewResponse | None = None
    