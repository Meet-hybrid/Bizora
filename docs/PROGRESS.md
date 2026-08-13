# Bizora — Project Progress & Handoff

> **Purpose of this document:** a checkpoint for the next session. Read this first,
> then continue from **"Next session: where we left off"** at the bottom.

**Project:** Bizora — *Your AI Business Mentor*
**Stack:** Python 3.12 / FastAPI / SQLAlchemy 2.0 / PostgreSQL 16 / Alembic / pytest (TDD)
**Branch:** `feat/postgresql-migration` — PR #1 **MERGED** onto `main`; PR #2 open (cycles 4 + 5)
**Next up:** merge PR #2, then **Authentication (JWT)** on a fresh `feat/auth` branch — plan in §5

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
| `GET/POST /businesses/{id}/accounts` | 200 list alphabetical; 201 create (name/type/opening_balance_cents, defaults 0); 404 unknown business; 422 invalid type or blank name |
| `GET/POST /businesses/{id}/categories` | 200 list alphabetical; 201 create (name/kind); 404 unknown business; 422 invalid kind/blank name; **409 duplicate name per business** (DB unique constraint, precise IntegrityError mapping) |

### Tests — **50 passing** against real Postgres (`bizora_test`)
- `test_profit_loss.py` — pure unit tests for `calculate_profit_loss` (sales − expenses; capital/withdrawals excluded)
- `test_repositories.py` — repository CRUD + profit integration
- `test_transactions_api.py` — POST /transactions contract
- `test_profit_loss_api.py` — profit-loss endpoint contract
- `test_transactions_list_api.py` — GET /transactions history view (ordering + full shape, type/date filters, filter composition, 422s, 404)
- `test_accounts_api.py` / `test_categories_api.py` — accounts & categories CRUD (list, create, 409 duplicates, per-business uniqueness, 422s)
- `conftest.py` — per-test clean DB (function-scoped schema reset) + shared `business_chain` fixture

---

## 2. Current state (verified 2026-08-13)

```
✅ 50 tests passing
✅ alembic check: no drift
✅ git tree clean on feat/postgresql-migration (fully pushed)
✅ PR #1 (github.com/Meet-hybrid/Bizora/pull/1) MERGED onto main
   (Postgres foundation, data layer, POST /transactions, profit-loss)
🔀 PR #2 (github.com/Meet-hybrid/Bizora/pull/2) OPEN — cycles 4 + 5
   (history view + accounts/categories CRUD)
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
- [x] **Accounts CRUD** (GET/POST per business) — done in TDD cycle 5
- [x] **Categories CRUD** (GET/POST per business, 409 duplicates) — done in TDD cycle 5
- [ ] **Pagination** for GET /transactions (limit/offset or cursor) when a business has thousands of transactions
- [ ] **Account/category names** in transaction responses (friendlier history UI — currently raw UUIDs)
- [ ] **Businesses CRUD** (real create/update, not the demo list endpoint)
- [ ] Currency formatting / reporting endpoints (period-based profit/loss)

### Core platform (the product vision)
- [ ] **Authentication (JWT)** — **plan locked in §5**; users sign in, own their businesses (multi-tenancy: every query scoped to the authenticated user — currently data is NOT user-scoped)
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
- [ ] Suite speed: per-test `drop_all/create_all` fine at 50 tests; revisit at ~100+
- [ ] CI pipeline (run pytest + alembic check on push)

---

## 4. Plan — next session (recommended order)

1. ~~TDD cycles 1–5~~ — done: finance loop complete (transactions, profit/loss, history, accounts, categories)
2. ~~Merge PR #1~~ — merged onto main
3. **Update local main** (`git checkout main && git pull`) — currently 7 behind origin
4. **Review + merge PR #2** (cycles 4 + 5), then branch fresh from `main`
5. **TDD: Authentication (JWT)** — follow the locked plan in §5 (2 sessions)
6. **Then:** Businesses CRUD + auth-scoped polish, then AI work (needs to know *whose* data it's analyzing)

---

## 5. Auth (JWT) — LOCKED PLAN (decided 2026-08-13)

**Decisions:** foreign business → **404** (hide existence, no enumeration) · **access token only** (~60 min) · **JSON login** · built on **new branch `feat/auth` from `main`** after PR #2 merges.

**Deps (Poetry):** `pyjwt` + `pwdlib[argon2]` (+ argon2-cffi). **No migration needed** — `users.hashed_password` already exists.

**Env:** `SECRET_KEY` (strong random, add to `.env.example`) + `TOKEN_EXPIRE_MINUTES=60`. Tests: set `SECRET_KEY` in conftest (same pattern as `DATABASE_URL`).

**Files:**
- `application/services/auth.py` — hash/verify (Argon2id via pwdlib), create/decode token (PyJWT, HS256, `exp` claim)
- `presentation/security.py` — `get_current_user` dependency (Bearer → decode → load user → 401 on any failure)
- `presentation/schemas.py` — `SignupRequest`, `LoginRequest`, `TokenOut`, `UserOut`
- `presentation/main.py` — `POST /auth/signup` (201/409 dup email/422), `POST /auth/login` (200/401 uniform message), `GET /auth/me`; **scope all 8 endpoints** to `current_user`; `GET /businesses` → "my businesses" (list_for_owner)

**Tests:** new `test_auth_api.py` (signup/login/me/scoping/expiry) + refactor ALL API tests to send `Authorization: Bearer` (conftest token helper on `business_chain`).

**Security checklist:** Argon2id defaults · uniform 401 message (don't leak which field is wrong) · expiry enforced · `SECRET_KEY` never committed · no passwords in logs/errors.

**Sizing:** Session A = deps + auth service + signup/login/me + `get_current_user`; Session B = scope endpoints + refactor tests + security review.

---

## Next session: where we left off

The finance loop is **complete**: record transactions, profit/loss, history with filters, accounts & categories CRUD — **50 tests green**, all on `feat/postgresql-migration`, pushed.
**Immediate steps:** (1) `git checkout main && git pull` (local main is 7 behind), (2) review + merge **PR #2** (github.com/Meet-hybrid/Bizora/pull/2 — cycles 4 + 5), (3) branch `feat/auth` from `main` and start the **JWT auth plan in §5**.

*Tips:* debug the *test's data* before the endpoint when tests fail mysteriously (fixture-unpacking bug cost us time) · when a review flags something, write a test for the fix first.
