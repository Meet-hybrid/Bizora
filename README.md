# Bizora — Your AI Business Mentor

AI-powered platform helping entrepreneurs and SMEs learn business concepts,
manage basic finances, and get AI-powered recommendations.

**Current status:** backend foundation on **PostgreSQL + FastAPI + Clean Architecture**,
Finance Tracker API in progress (TDD).

## Documentation

- **[docs/PROGRESS.md](docs/PROGRESS.md)** — what we've achieved, what's left, and the plan for the next session. **Read this first.**

## Quick start

```bash
export PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring
cd /home/meethybrid/Desktop/Bizora
.venv/bin/python -m pytest          # run the test suite (needs Docker Postgres)
```

See `docs/PROGRESS.md` for full environment setup and run instructions.
