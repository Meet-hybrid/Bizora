# Bizora — Your AI Business Mentor

AI-powered platform helping entrepreneurs and SMEs learn business concepts,
manage basic finances, and get AI-powered recommendations.

**Current status:** Finance Tracker complete end-to-end on **PostgreSQL + FastAPI +
Clean Architecture** (TDD) — JWT auth, businesses/accounts/categories/transactions
CRUD with profit & loss, an **AI Business Assistant** (`gpt-4o-mini`), and a
**React + Vite + TypeScript** web app with signup/login, dashboard, record forms,
and an Ask Bizora chat panel. Default business currency: **NGN**.

## Documentation

- **[docs/PROGRESS.md](docs/PROGRESS.md)** — what we've achieved, what's left, and the plan for the next session. **Read this first.**

## Quick start

```bash
export PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring
cd /home/meethybrid/Desktop/Bizora
.venv/bin/python -m pytest          # run the test suite (needs Docker Postgres)
```

See `docs/PROGRESS.md` for full environment setup and run instructions.
