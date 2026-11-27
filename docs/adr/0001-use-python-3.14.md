# 0001 — Use Python 3.14

- **Status:** Accepted
- **Date:** 2026-11-27

## Context

The project spec initially chose Python 3.12. The home server runs Ubuntu 26.04 LTS,
which ships Python 3.14.4, and Python 3.12 is not installed. Installing an extra
Python version would require an additional tool or a third-party repository, and
changing the system Python is risky because Ubuntu itself depends on it.

To avoid "works on my machine" problems, the Python version must be the same in
local development, CI and the Docker image.

## Decision

Use Python 3.14 in all environments: local development (virtualenv on the server),
CI (GitHub Actions) and the Docker image.

## Consequences

- The Dockerfile uses the `python:3.14-slim` base image.
- The CI workflow uses `python-version: "3.14"`.
- `pyproject.toml` sets `requires-python = ">=3.14"`.
- The project spec (section 3) is updated from Python 3.12 to 3.14.
- Positive: no extra installation on the server, access to the latest language
  features and a longer security support period.
- Risk: some libraries may take time to support a new Python version. If a
  dependency does not support 3.14, we will need to pin an older version of it
  or revisit this decision.
