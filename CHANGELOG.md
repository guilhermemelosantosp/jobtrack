# Changelog

All notable changes to this project are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-01

### Added
- FastAPI application with `GET /health` liveness endpoint and test.
- `pyproject.toml` with Ruff and pytest configuration.
- pre-commit hooks: Ruff, whitespace, end-of-file, YAML/TOML checks, private key detection.
- Multi-stage Dockerfile running as a non-root user, with healthcheck.
- Docker Compose stack with PostgreSQL 16 (database not exposed to the host).
- GitHub Actions CI: pre-commit, tests and Docker image build.
- README, `.env.example` and ADR 0001 (Python 3.14).

## [0.2.0] - 2026-12-07

### Added
- Data models for applications, companies, platforms, areas and status history.
- Alembic migrations, applied automatically by a one-shot `migrate` service before the app starts.
- Idempotent seed of platforms (Gupy, LinkedIn, ...) and areas (Infraestrutura, DevOps, ...).
- Business rules: first status event on creation, case-insensitive company reuse,
  duplicate job URL detection linking to the existing application, local-timezone default date.
- REST API under `/api/v1` (applications CRUD, status history, companies, platforms, areas).
- HTML pages (Jinja2 + Pico.css): list, create/edit form with pt-BR validation messages, detail page with history, delete with confirmation.
- `GET /ready` readiness endpoint with database check.
- Structured JSON logging for the app and Uvicorn.

### Security
- HTML output auto-escaped (tested against XSS); job URLs restricted to http/https.
- Delete only via POST (GET returns 405); Post/Redirect/Get to avoid duplicate submissions.
- Development override exposes PostgreSQL on 127.0.0.1 only.
