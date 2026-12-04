# PIVOT — Technical & Security Audit (`AUDIT.md`)

**Audit Date:** 2026-12-04  
**Repository:** `Pivot` (MySQL -> PostgreSQL AI-Powered Schema Migration Platform)  
**Baseline Test Status:** 93/93 backend tests passing (`pytest` on SQLite test fixture); Frontend production build passing (`vite build`).

---

## 1. Current Architecture Overview

- **Frontend (`frontend/`)**: React 19 + Vite 8 + Tailwind CSS v4 SPA.
  - Pages: `LandingPage`, `AuthPage`, `DashboardPage`, `UploadPage`, `ReviewPage`, `ReportsPage`.
  - State: `AuthContext`, `ProjectContext`, `MigrationContext`.
  - API Client: `frontend/src/services/apiClient.js` (REST calls with Bearer JWT stored in `localStorage` under `pivot.accessToken`).
- **Backend (`backend/`)**: FastAPI + SQLAlchemy 2.x + Alembic + Pydantic v2.
  - Routers: `routers/auth.py`, `routers/projects.py`, `routers/migrations.py`, plus direct endpoints in `app/main.py`.
  - Core Engine: `services/schema_parser.py` (SQLGlot), `services/type_mapper.py`, `services/migration_rules.py`, `services/sql_generator.py`, `services/schema_analysis.py`, `services/schema_diff.py`, `services/risk_engine.py`, `services/readiness_engine.py`.
  - AI & ML: `services/ai_migration_reviewer.py` (OpenAI Responses API with deterministic fallback), `ml/` (`ExtraTreesClassifier` trained on 540 schemas, 21 features, 90.74% test accuracy / 86.57% 5-fold CV).
  - Reporting & Telemetry: `services/report_service.py` (ReportLab PDF), `services/metrics_service.py` (in-memory request telemetry + DB impact summary).
- **Database & Infra**:
  - `docker-compose.yml` defines only `postgres:17` (`pivot-postgres`).
  - `backend/app/database.py` supports PostgreSQL and SQLite (`sqlite:///./pivot.db` currently active in local `.env`).

---

## 2. Bugs & Functional Gaps

1. **No Real PostgreSQL Execution Verification**
   - `services/readiness_engine.py` validates generated DDL with `sqlglot.parse(..., read="postgres")`, which checks syntax only—not actual PostgreSQL 14/15/16 execution semantics (reserved keywords, constraint ordering, sequence creation, trigger/function syntax, `ENUM`/`SET` types).
2. **MySQL Edge-Case Coverage Gaps**
   - `services/type_mapper.py` and `services/schema_parser.py` lack full conversion support for `ENUM`, `SET`, spatial types (`GEOMETRY`, `POINT`, `POLYGON`), zero-dates (`0000-00-00`), generated/virtual columns, table partitions, views, stored routines, and charset/collation clauses.
3. **Unverified LLM Default Model & Unconstrained Output**
   - `services/ai_migration_reviewer.py` defaults `OPENAI_MODEL` to `"gpt-6-luna"` (line 12). While JSON structure is validated, any SQL snippets suggested in `recommendations` are not AST-validated via SQLGlot or dry-run checked, and no confidence score is attached to AI reviews.
4. **In-Memory Telemetry Loss**
   - `services/metrics_service.py` stores latency/request counts in an in-memory `deque(maxlen=500)`—all runtime metrics are lost on server restart and cannot aggregate across multiple workers.
5. **Synchronous Heavy Processing**
   - `POST /api/projects/{project_id}/migrations` and `POST /api/migration/generate-sql` execute parsing, SQL generation, ML inference, and external OpenAI calls synchronously inside the HTTP request lifecycle, risking timeouts on large enterprise schemas (1000+ tables) or slow LLM responses.
6. **Repository Path / Case Mismatch**
   - `git status` tracks `Backend/app/database.py` (capital `B`), while the workspace directory is `backend/` on Windows.

---

## 3. Security Risks

1. **Unauthenticated Public Endpoints (`backend/app/main.py`)**
   - `/api/schema/analyze`, `/api/schema/diff`, `/api/ml/predict-complexity`, `/api/migration/generate-sql`, `/api/migration/review`, `/api/metrics`, and `/api/ml/metrics` have no authentication or rate limiting. An unauthenticated caller can exhaust OpenAI API quota via `/api/migration/review` or probe platform metrics.
2. **Authentication & Token Lifecycle (`services/auth_service.py`, `services/jwt_service.py`, `frontend/src/services/apiClient.js`)**
   - Passwords use `bcrypt` instead of Argon2id.
   - Access tokens have no refresh token rotation, no `jti` revocation list, and local `.env` sets `JWT_ACCESS_TOKEN_EXPIRE_MINUTES=1440` (24 hours).
   - Frontend stores JWTs in `localStorage` (`pivot.accessToken`), making tokens readable if any XSS occurs.
3. **External LLM Data Leakage (`services/ai_migration_reviewer.py`)**
   - Full schema analysis and generated SQL (including proprietary table/column names and business logic) are sent to OpenAI without identifier redaction or an offline/local LLM option.
4. **Missing Security Controls**
   - No rate limiting on `/api/auth/login` or `/api/auth/register` (brute-force / credential-stuffing exposure).
   - No immutable audit log for auth events, project mutations, or migration runs.
   - No security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `CSP`).
   - No automated dependency vulnerability scanning, secret scanning, or SBOM generation.

---

## 4. Technical Debt

- **Root-level test file**: `backend/test_type_mapper.py` lives outside `backend/tests/`.
- **Legacy mock data**: `frontend/src/data/mockData.js` remains in the frontend bundle.
- **ML Model Governance**: Model training uses synthetic + 60 curated schemas; lacks MAE effort-prediction model, formal Model Card, versioned model registry, and real-world 100+ schema benchmark suite.
- **Containerization**: No `Dockerfile` for `backend` or `frontend`; `docker-compose.yml` lacks Redis, healthchecks, and non-root execution.
- **SQLite vs. PostgreSQL in local dev**: `backend/.env` currently points to `sqlite:///./pivot.db` while production targets PostgreSQL.

---

## 5. Missing Tests & Quality Gates

- **Real PostgreSQL Integration Tests**: No Testcontainers tests executing generated DDL against PostgreSQL 14/15/16.
- **Code Coverage & Static Analysis**: No `pytest-cov` (`>= 85%` gate), `ruff` linting, or `mypy` type checking configured.
- **Contract, Load & E2E Tests**: No OpenAPI contract tests, no `k6` load tests for 1000+ table schemas, and no Playwright/Cypress E2E tests verifying the frozen UI behavior.
- **CI/CD**: No `.github/workflows/` pipeline for automated testing, security scanning, or container builds.
