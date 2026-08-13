# Bizora — Project Progress & Handoff

> **Purpose of this document:** a checkpoint for the next session. Read this first,
> then continue from **"Next session: where we left off"** at the bottom.

**Project:** Bizora — *Your AI Business Mentor*
**Stack:** Python 3.12 / FastAPI / SQLAlchemy 2.0 / PostgreSQL 16 / Alembic / pytest (TDD)
**Branch:** `feat/postgresql-migration` — PR #1 **MERGED** onto `main`; PR #2 open for the cycle-4 work

---

## 1. What we have achieved

### Foundation (committed on `main`)
- FastAPI app + Clean Architecture skeleton (`presentation` / `domain` / `db`)
- Initial MySQL schema + SQLAlchemy models + Alembic wiring

### PostgreSQL migration (commits `eab3956` → `f66f633` on branch)
| Area | What changed |
|---|---|
| **Dependencies** | `pymysql` → `psycopg2-binary`; Poetry `package-mode=false`; `[tool.poetry.group.dev.dependencies]` |
| **Schema** (`db/schema.sql`) | Native `UUID`, `TIMESTAMPTZ`, real `ENUM` types, FK constraints, `business_profit` view |
| **ORM models** (`domain/models.py`) | `Uuid` types, **real ForeignKey constraints** (`ON DELETE CASCADE`/`SET NULL`), proper `str, Enum` classes, `BigInteger` money (cents), `server_default=now()`, query indexes, unique category constraint |
| **Migration** | Initial Alembic revision incl. `business_profit` view, indexes, **resilient downgrade** (view-first, `IF EXISTS`, enum cleanup) — round-trip verified |
| **DB layer** | `db/session.py` (engine + `get_db` Unit-of-Work dependency), `db/repositories.py` (BaseRepository + per-model repos) |
| **Setup** | `setup_db.py` (Postgres), `.env` + `.env.example`, `bizora_test` DB created |

### Finance Tracker — first features (TDD)
| Endpoint | Behavior |
|---|---|
| `GET /health` | Health check |
| `GET /businesses` | List businesses (demo) |
| `POST /transactions` | 201 create; 422 invalid (negative amount, unknown type, naive timestamp); 404 unknown business/account; 422 account-not-owned-by-business |
| `GET /businesses/{id}/profit-loss` | 200 `{sales_cents, expenses_cents, profit_cents}`; 404 unknown business |
| `GET /businesses/{id}/transactions` | 200 history newest-first; `?type=` / `?date_from` / `?date_to` filters (bounds inclusive, tz-aware enforced); 422 naive dates / inverted range / unknown type; 404 unknown business. Filters pushed into SQL WHERE (uses model indexes) |

### Tests — **31 passing** against real Postgres (`bizora_test`)
- `test_profit_loss.py` — pure unit tests for `calculate_profit_loss` (sales − expenses; capital/withdrawals excluded)
- `test_repositories.py` — repository CRUD + profit integration
- `test_transactions_api.py` — POST /transactions contract
- `test_profit_loss_api.py` — profit-loss endpoint contract
- `test_transactions_list_api.py` — GET /transactions history view (ordering + full shape, type/date filters, filter composition, 422s, 404)
- `conftest.py` — per-test clean DB (function-scoped schema reset) + shared `business_chain` fixture

---

## 2. Current state (verified 2026-08-13)

```
✅ 31 tests passing
✅ alembic check: no drift
✅ git tree clean on feat/postgresql-migration (fully pushed)
✅ PR #1 (github.com/Meet-hybrid/Bizora/pull/1) MERGED onto main
   (Postgres foundation, data layer, POST /transactions, profit-loss)
🔀 PR #2 (github.com/Meet-hybrid/Bizora/pull/2) OPEN — cycle-4 history view
   (GET /transactions + this docs update)
⚠️ local main is behind origin/main — run: git checkout main && git pull
```

### How to run (environment notes for tomorrow)
```bash
# Poetry lives in a dedicated venv (system Python is PEP-668 protected)
export PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring   # REQUIRED — avoids Poetry hang
export PATH="$HOME/.poetry-venv/bin:$PATH"                     # poetry binary

cd /home/meethybrid/Desktop/Bizora

# Run tests (uses bizora_test in Docker Postgres — must be running)
.venv/bin/python -m pytest

# Run the API
cd backend/src && /home/meethybrid/Desktop/Bizora/.venv/bin/uvicorn presentation.main:app --port 8000

# DB (Docker): meet-postgres (user/pass meet/meet, db bizora / bizora_test)
docker exec meet-postgres psql -U meet -d bizora
```

---

## 3. What we are yet to achieve

### Finance Tracker completion (immediate)
- [x] **GET /transactions** with filtering (type, date range) — done in TDD cycle 4
- [ ] **Pagination** for GET /transactions (limit/offset or cursor) when a business has thousands of transactions
- [ ] **Account/category names** in transaction responses (friendlier history UI — currently raw UUIDs)
- [ ] **Accounts CRUD** (POST/GET/UPDATE/DELETE accounts per business)
- [ ] **Categories CRUD** (POST/GET categories per business; enforce unique name rule already in DB)
- [ ] **Businesses CRUD** (real create/update, not the demo list endpoint)
- [ ] Currency formatting / reporting endpoints (period-based profit/loss)

### Core platform (the product vision)
- [ ] **Authentication** — JWT vs session decision; users sign in, own their businesses (multi-tenancy: every query scoped to the authenticated user — currently data is NOT user-scoped)
- [ ] **AI Business Assistant** — chat with the LLM (needs provider integration + Qdrant is already running for RAG)
- [ ] **AI Business Insights** — computed from Finance Tracker data + LLM
- [ ] **Business Learning Hub** — content + search (Qdrant embeddings)
- [ ] **Business Plan Generator** — LLM-powered
- [ ] Frontend (React/Next.js decision from ROLE brief)

### Engineering quality (keep doing)
- [x] **Merge PR #1** — merged onto main; cycle-4 work is in PR #2
- [ ] Auth-scoped data access (no leaking between users — security-critical)
- [ ] Error handling middleware (consistent error responses, 500 logging)
- [ ] `business_profit` view is NOT in test DB (create_all skips views) — needed if tests query it
- [ ] Suite speed: per-test `drop_all/create_all` fine at 31 tests; revisit at ~100+
- [ ] CI pipeline (run pytest + alembic check on push)

---

## 4. Plan — next session (recommended order)

1. ~~Push + TDD: GET /transactions~~ — done in cycle 4; pagination + names deferred (see section 3)
2. ~~Merge PR #1~~ — merged onto main (PR #2 now carries the cycle-4 work)
3. **Update local main** (`git checkout main && git pull`) — currently 7 behind origin
4. **Review + merge PR #2** once the history view is reviewed, then branch fresh from `main`
5. **TDD: Accounts + Categories CRUD** — completes the Finance Tracker data model
6. **Then decide:** authentication (multi-tenancy) before AI work, since the AI features need to know *whose* data they're analyzing

---

## Next session: where we left off

The last thing we did was finish **TDD cycle 4** (GET /transactions history view with
type/date filters) — 31 tests green. It lives in **PR #2** (github.com/Meet-hybrid/Bizora/pull/2)
because PR #1 was already merged onto main. **Next steps: pull latest main locally,
review + merge PR #2, then TDD cycle 5 (Accounts + Categories CRUD)** which completes
the Finance Tracker data model.

*Tip from this session:* when a test fails mysteriously, debug the *test's data* before
the endpoint — we lost time to a fixture-unpacking bug (owner UUID vs business UUID).

*Tip from cycle 4:* when a code review flags something, write a test for the fix first —
rename of `_ensure_tz_aware` → `ensure_tz_aware` and the combined-filter test both
landed as tests before code.
