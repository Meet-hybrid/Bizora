# Bizora — Project Progress & Handoff

> **Purpose of this document:** a checkpoint for the next session. Read this first,
> then continue from **"Next session: where we left off"** at the bottom.

**Project:** Bizora — *Your AI Business Mentor*
**Stack:** Python 3.12 / FastAPI / SQLAlchemy 2.0 / PostgreSQL 16 / Alembic / pytest (TDD)
**Branch:** `feat/auth` — PRs #1 + #2 **MERGED** onto `main`; PR #3 **OPEN** (auth: sessions A + B)
**Next up:** review + merge PR #3 (github.com/Meet-hybrid/Bizora/pull/3), then **Businesses CRUD** to complete the signup → profit-loss loop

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
| `GET /businesses` | Auth-scoped "my businesses" (replaced the unauthenticated demo list — Session B) |
| `POST /transactions` | 201 create; 422 invalid (negative amount, unknown type, naive timestamp); 404 unknown business/account; 422 account-not-owned-by-business |
| `GET /businesses/{id}/profit-loss` | 200 `{sales_cents, expenses_cents, profit_cents}`; 404 unknown business |
| `GET /businesses/{id}/transactions` | 200 history newest-first; `?type=` / `?date_from` / `?date_to` filters (bounds inclusive, tz-aware enforced); 422 naive dates / inverted range / unknown type; 404 unknown business. Filters pushed into SQL WHERE (uses model indexes) |
| `GET/POST /businesses/{id}/accounts` | 200 list alphabetical; 201 create (name/type/opening_balance_cents, defaults 0); 404 unknown business; 422 invalid type or blank name |
| `GET/POST /businesses/{id}/categories` | 200 list alphabetical; 201 create (name/kind); 404 unknown business; 422 invalid kind/blank name; **409 duplicate name per business** (DB unique constraint, precise IntegrityError mapping) |

### Authentication (TDD sessions A + B — commits `4ce5264`, `5e5d2c8` on `feat/auth`)
| Endpoint / piece | Behavior |
|---|---|
| `POST /auth/signup` | 201 + bearer token (auto-login); 409 duplicate email (DB constraint); 422 short password / invalid email; email normalized (trim + lowercase) |
| `POST /auth/login` | 200 + token; 401 uniform message AND uniform timing (dummy-hash burn — no email enumeration via response time) |
| `GET /auth/me` | 200 profile; `hashed_password` never in any response |
| `get_current_user` (`presentation/security.py`) | Bearer → decode → load user → 401 on any failure (with `WWW-Authenticate`); missing-`sub` hardened (401 not 500) |
| **All 8 business endpoints** | Require `current_user` + `_require_owned_business` → ONE 404 for missing OR foreign business (existence hidden, no UUID enumeration) |
| `GET /businesses` | Now "my businesses" (`list_for_owner` + `BusinessOut`) |
| Auth service (`services/auth.py`) | Argon2id (pwdlib) + PyJWT HS256 (`sub`/`iat`/`exp`); deps `pyjwt`, `pwdlib[argon2]`, `email-validator`; env `SECRET_KEY` (gitignored) + `TOKEN_EXPIRE_MINUTES` |

### Tests — **76 passing** against real Postgres (`bizora_test`)
- `test_profit_loss.py` — pure unit tests for `calculate_profit_loss` (sales − expenses; capital/withdrawals excluded)
- `test_repositories.py` — repository CRUD + profit integration
- `test_transactions_api.py` — POST /transactions contract
- `test_profit_loss_api.py` — profit-loss endpoint contract
- `test_transactions_list_api.py` — GET /transactions history view (ordering + full shape, type/date filters, filter composition, 422s, 404)
- `test_accounts_api.py` / `test_categories_api.py` — accounts & categories CRUD (list, create, 409 duplicates, per-business uniqueness, 422s)
- `test_auth_api.py` — signup/login/me contract (hashing uniqueness, email normalization, expiry, deleted user, missing sub, whitespace name)
- `test_scoping_api.py` — every business endpoint: 401 without/invalid token, foreign business → 404, my-businesses-only, empty for fresh user
- `helpers.py` — shared `auth_headers_for(user)` Bearer-header builder
- `conftest.py` — per-test clean DB (function-scoped schema reset) + shared `business_chain` fixture; **hard-assigns** `DATABASE_URL`/`SECRET_KEY` (safety fix, see §5)

---

## 2. Current state (verified 2026-08-13)

```
✅ 76 tests passing (auth included)
✅ alembic check: no drift
✅ git tree clean on feat/auth (fully pushed)
✅ PR #1 MERGED — Postgres foundation + data layer + POST /transactions + profit-loss
✅ PR #2 MERGED — history view + accounts/categories CRUD (cycles 4 + 5)
🔀 PR #3 (github.com/Meet-hybrid/Bizora/pull/3) OPEN — auth sessions A + B
   (signup/login/me, get_current_user, all 8 endpoints scoped, "my businesses")
⚠️ local main may be behind origin/main — run: git checkout main && git pull
```

### How to run (environment notes for tomorrow)
```bash
# Poetry lives in a dedicated venv (system Python is PEP-668 protected)
export PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring   # REQUIRED — avoids Poetry hang
export PATH="$HOME/.poetry-venv/bin:$PATH"                     # poetry binary
# IMPORTANT: do NOT export DATABASE_URL in your shell. conftest hard-forces
# bizora_test, but an ambient var pointing at dev `bizora` once made the suite's
# drop_all target the DEV database (blocked by the business_profit view).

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
- [ ] **Businesses CRUD** — POST/PUT /businesses; `GET /businesses` is now auth-scoped "my businesses", but there is still NO way to create one via the API
- [ ] Currency formatting / reporting endpoints (period-based profit/loss)

### Core platform (the product vision)
- [x] **Authentication (JWT)** — done (sessions A + B, §5): signup/login/me + every endpoint scoped to the owner
- [ ] **AI Business Assistant** — chat with the LLM (needs provider integration + Qdrant is already running for RAG)
- [ ] **AI Business Insights** — computed from Finance Tracker data + LLM
- [ ] **Business Learning Hub** — content + search (Qdrant embeddings)
- [ ] **Business Plan Generator** — LLM-powered
- [ ] Frontend (React/Next.js decision from ROLE brief)

### Engineering quality (keep doing)
- [x] **Merge PR #1 + PR #2** — Postgres foundation, finance loop, cycles 4 + 5 all on main
- [x] Auth-scoped data access — all 8 business endpoints require Bearer + ownership (no leaking between users)
- [ ] Error handling middleware (consistent error responses, 500 logging)
- [ ] `business_profit` view is NOT in test DB (create_all skips views) — needed if tests query it
- [ ] Suite speed: per-test `drop_all/create_all` fine at 76 tests; revisit at ~100+
- [ ] CI pipeline (run pytest + alembic check on push)

---

## 4. Plan — next session (recommended order)

1. ~~TDD cycles 1–5~~ — done: finance loop complete
2. ~~PR #1~~ — merged
3. ~~PR #2~~ (cycles 4 + 5) — merged
4. ~~Authentication sessions A + B~~ — done on `feat/auth` (PR #3 open)
5. **Review + merge PR #3**, then `git checkout main && git pull` to sync local
6. **Businesses CRUD** — POST /businesses doesn't exist yet (creation is the missing piece of the loop)
7. **Then:** pagination + names in transaction history, error-handling middleware, CI — then AI work (needs to know *whose* data it's analyzing)

---

## 5. Auth (JWT) — DONE (sessions A + B; plan locked 2026-08-13, built same day)

**Decisions that shipped:** foreign business → **404** (hide existence, no enumeration) · **access token only** (~60 min) · **JSON login** · built on `feat/auth` from `main`.

**What was built:**
- `application/services/auth.py` — Argon2id hashing (pwdlib) + PyJWT HS256 (`sub`/`iat`/`exp`); `DUMMY_HASH` equalizes login timing for unknown emails
- `presentation/security.py` — `get_current_user` (HTTPBearer auto_error=False), uniform 401s with `WWW-Authenticate`, missing-`sub` → 401 (not 500)
- `POST /auth/signup` (201 + token / 409 dup email / 422) · `POST /auth/login` (200 / 401 uniform message AND timing) · `GET /auth/me` (never leaks `hashed_password`)
- All 8 business endpoints: `current_user: User = Depends(get_current_user)` + `_require_owned_business` (ONE 404 for missing/foreign)
- `GET /businesses` → "my businesses" (`list_for_owner` + `BusinessOut`); unauthenticated demo list gone
- Deps: `pyjwt` + `pwdlib[argon2]` + `email-validator`. Env: `SECRET_KEY` (gitignored) + `TOKEN_EXPIRE_MINUTES=60` in `.env` / `.env.example`. **No migration needed** — `users.hashed_password` already existed.

**Security findings caught in review (each fixed test-first):**
1. **Login timing side-channel** — a uniform *message* wasn't enough: unknown-email was instant vs ~100ms Argon2, leaking which emails exist. Fixed with a precomputed `DUMMY_HASH` burn (test-locked).
2. **Missing `sub` claim → 500** — a validly-signed token without a subject crashed instead of 401ing. Hardened + test-locked.
3. **Whitespace name stored as-is** → stripped to `None` (test-locked).
4. **conftest `setdefault` footgun** — an ambient `DATABASE_URL` (e.g. exported in a shell) silently routed the suite at the dev DB; the suite's `drop_all` would have wiped it. conftest now **hard-assigns** `DATABASE_URL`/`SECRET_KEY`.

**Tests:** `test_auth_api.py` (17) + `test_scoping_api.py` (9) — **76 total**. **Out of MVP scope (noted, not built):** password reset, refresh tokens, email verification.

---

## Next session: where we left off

The **full Finance Tracker loop is now user-owned**: signup → create a business's accounts/categories → record transactions → profit/loss + filtered history — all behind auth. **76 tests green** on `feat/auth`, pushed, **PR #3** open (github.com/Meet-hybrid/Bizora/pull/3).
**Immediate steps:** (1) review + merge **PR #3**, (2) `git checkout main && git pull` to sync local, (3) next slice: **Businesses CRUD** — there's no `POST /businesses` yet (businesses can only be seeded), then pagination/names in transaction history, then the AI work.

*Tips:* debug the *test's data* before the endpoint when tests fail mysteriously (fixture-unpacking bug cost us time) · when a review flags something, write a test for the fix first.
