# 🗂️ JobTrack

[![CI](https://github.com/guilhermemelosantosp/jobtrack/actions/workflows/ci.yml/badge.svg)](https://github.com/guilhermemelosantosp/jobtrack/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Ubuntu](https://img.shields.io/badge/Ubuntu_Server-26.04-E95420?logo=ubuntu&logoColor=white)

> **Self-hosted job application tracker, running 24/7 on a home Ubuntu server.**
> Built as a hands-on DevOps project: containers, CI, Linux administration — and later cloud and IaC.

**PT-BR:** Aplicação self-hosted para registrar e acompanhar minhas candidaturas a vagas
(empresa, cargo, plataforma, data e status). Roda 24/7 em um notebook com Ubuntu Server via Docker
Compose e evolui em fases pequenas — do CRUD até deploy na AWS com Terraform. É também meu
laboratório prático de transição de Suporte de TI para Infraestrutura/DevOps.

---

## 💡 Why this project?

I apply to jobs on Gupy, LinkedIn, Indeed and company websites. Keeping track of *where*, *when*
and *what status* became impossible with spreadsheets and memory.

Instead of using a ready-made tool, I decided to **build and operate my own** — treating it like a
real production service: version control, automated checks, containers, a Linux server that
survives reboots, and documented decisions.

## 🏗️ Architecture

```mermaid
flowchart LR
    U["Browser / curl<br/>(home network)"] -->|":8000"| APP

    subgraph SRV["Ubuntu Server 26.04 — Docker Compose"]
        APP["app<br/>FastAPI + Uvicorn<br/>non-root user"]
        DB[("db<br/>PostgreSQL 16")]
        VOL[("volume<br/>db-data")]
        APP -->|"internal network only"| DB
        DB --- VOL
    end

    DEV["git push"] --> CI["GitHub Actions<br/>pre-commit · pytest · docker build"]
```

- The **database is not exposed** outside the Docker network — only the app container can reach it.
- Data lives in a **named volume**, so containers are disposable and data is not.
- Both services use **healthchecks** and `restart: unless-stopped` — the stack comes back
  automatically after a server reboot.

## 🧰 Tech stack

| Area | Tools | Why |
|---|---|---|
| Backend | Python 3.14, FastAPI, Uvicorn | Typed, fast, auto-generated API docs |
| Database | PostgreSQL 16 | Production-grade relational DB |
| Containers | Docker (multi-stage build), Docker Compose | Same setup on laptop, VM or cloud |
| Quality | Ruff, pytest, pre-commit | Lint, format and test before every commit |
| CI | GitHub Actions | Lint + tests + image build on every push |
| Server | Ubuntu Server 26.04 LTS | Hardened home server (see [runbook](deploy/server-setup.md)) |

## 🚀 Quick start

Requirements: Docker Engine with the Compose plugin.

```bash
git clone https://github.com/guilhermemelosantosp/jobtrack.git
cd jobtrack
cp .env.example .env                       # set a strong POSTGRES_PASSWORD
docker compose -f deploy/compose.yml up -d --build
curl http://localhost:8000/health          # {"status":"ok"}
```

Interactive API docs: <http://localhost:8000/docs>

## 🛠️ Local development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install          # run lint/format checks on every commit
pytest -v                   # run tests
uvicorn app.main:app --reload
```

## ✅ CI pipeline

Every push and pull request runs on GitHub Actions:

```
lint-test  ──►  docker-build
```

1. **lint-test** — installs the project from scratch, runs all pre-commit hooks
   (Ruff, trailing whitespace, YAML/TOML validation, private key detection) and the test suite.
2. **docker-build** — builds the production image, only if lint and tests pass.

The same `.pre-commit-config.yaml` runs locally and in CI, so the rules never drift apart.

## 🔒 Security decisions

- Container runs as a **non-root user**.
- **Secrets only in `.env`** (git-ignored), never baked into the image (`.dockerignore`).
- **Database port not published** to the host.
- Pre-commit hook blocks commits containing **private keys**.
- CI runs with **read-only** repository permissions.
- Server access via **SSH keys only** — password and root login disabled.
- **ufw** denies all inbound traffic except SSH from the home LAN; **fail2ban** bans brute-force attempts.
- **Automatic security updates** with unattended-upgrades (auto-reboot at 04:00).
- Full server hardening steps: [`deploy/server-setup.md`](deploy/server-setup.md)

## 📁 Project structure

```
app/
├── main.py              # FastAPI app factory
└── modules/
    └── health/          # GET /health — liveness check
tests/                   # pytest, mirrors app/modules
deploy/compose.yml       # app + PostgreSQL stack
docs/adr/                # Architecture Decision Records
.github/workflows/ci.yml # CI pipeline
Dockerfile               # multi-stage, non-root
```

## 🗺️ Roadmap

- [x] **Phase 0** — Bootstrap: FastAPI, Docker, CI, pre-commit
- [ ] **Phase 1** — Core CRUD for applications (MVP)
- [ ] **Phase 2** — Status history, filters and search
- [ ] **Phase 3** — Dashboard and metrics
- [ ] **Phase 4** — CSV import/export, automated backups with systemd timers
- [ ] **Phase 5** — Authentication
- [ ] **Phase 6** — Secure remote access (Tailscale / Cloudflare Tunnel) + monitoring
- [ ] **Phase 7** — AWS deployment with Terraform and CD pipeline

## 📚 What I learned

- **Containers are disposable, volumes are not.** I proved it by creating data, running
  `docker compose down`, starting again and querying the same row.
- **Docker bypasses `ufw`.** Published ports are written directly to `iptables`, so a host firewall
  alone does not protect a container port.
- **`pip` never removes packages** that were dropped from `pyproject.toml`. A local virtualenv
  drifts over time — CI catches this because it always installs from scratch.
- **A failing test is proof the test works.** I broke the `/health` response on purpose to watch the
  test catch it.
- **Public vs. private SSH keys:** `IdentityFile` must point to the private key; fixing the
  permission warning on the `.pub` file would only hide the real problem.
- **Same version everywhere.** Python 3.14 is pinned in development, CI and the Docker image — the
  decision is recorded in [ADR 0001](docs/adr/0001-use-python-3.14.md).

  - **Config precedence is not universal.** In `sshd` the *first* match wins (Ubuntu's
  `50-cloud-init.conf` silently re-enabled password login until my file was named `01-…`);
  in NetworkManager the *last* file wins (a packaged `default-wifi-powersave-on.conf`
  overrode mine). I now always check the **effective** config (`sshd -T`,
  `NetworkManager --print-config`, `apt-config dump`) instead of the file I edited.
- **Troubleshooting with evidence:** a sawtooth ping pattern (12 → 111 ms) pointed to Wi-Fi
  power saving. Turning it off dropped average LAN latency from 51 ms to 1 ms — and a reboot
  test proved my first permanent fix had not actually applied.

## 📝 Architecture decisions

Significant technical choices are documented as ADRs in [`docs/adr/`](docs/adr/).

## 👤 Author

**Guilherme Melo** — IT Support → Infrastructure / DevOps
[LinkedIn](https://www.linkedin.com/in/guilherme-melosp/) · [GitHub](https://github.com/guilhermemelosantosp)
