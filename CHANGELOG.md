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
