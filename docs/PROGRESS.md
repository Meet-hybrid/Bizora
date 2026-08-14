# Bizora — Project Progress & Handoff

> **Purpose of this document:** a checkpoint for the next session. Read this first,
> then continue from **"Next session: where we left off"** at the bottom.

**Project:** Bizora — *Your AI Business Mentor*
**Stack:** Python 3.12 / FastAPI / SQLAlchemy 2.0 / PostgreSQL 16 / Alembic / pytest (TDD)
**Branch:** `main` (in sync) — PRs #1–#10 **MERGED**
**Next up:** pagination + friendly names in transaction history, error-handling middleware, CI — then AI Insights / Learning Hub / Plan Generator. The Finance Tracker is fully clickable end-to-end.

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

### Businesses CRUD (PR #4, merged)
| Endpoint | Behavior |
|---|---|
| `POST /businesses` | 201 create owned by the authenticated user; `owner_id` comes from the **token, never the body**; name required/non-blank; currency optional — **defaults to NGN (Naira)**, normalized at the edge (`" ngn "` → `NGN`); 401 without token; 422 blank name / invalid currency |

### AI Business Assistant (PR #5, merged)
| Piece | Behavior |
|---|---|
| `POST /businesses/{id}/assistant` | Owner-scoped; gathers the business's REAL data (profit/loss, accounts, categories, recent transactions) → text snapshot → LLM (`gpt-4o-mini`); clean **502** on provider failure, **503** without `OPENAI_API_KEY` |
| `assistant.py` | `build_business_context` (pure data→text) + `ask_assistant` (injectable client — tests fake it, never the real API) |
| Design | **No RAG for MVP** — finance data is small, full-context injection beats retrieval; revisit when context outgrows the prompt |

### Web app (React + Vite — PRs #6–#10 merged)
- Vite + React + TS SPA in `frontend/`; dev proxy `/api` → `:8000` (no CORS needed in dev)
- Signup/login · dashboard (my businesses, **create-business form** — PR #8) · business page (profit/loss cards, accounts, categories, transactions table) · **Ask Bizora chat panel** (PR #7)
- **Record-transactions UI (PR #9, merged):** `TransactionForm` (sale/expense/capital/withdrawal; category filtered by type — income for sales, expense for expenses, none for capital/withdrawal; tz-aware `datetime-local` → UTC) + `AccountForm` + `CategoryForm` on the business page — profit/loss cards refresh on create
- **Write-commit timing fix (PR #10, merged):** `3578bc1` — endpoints now `commit()` explicitly BEFORE the response is sent, so a client that immediately reads what it wrote can never race the commit (real reproduced bug: signup → `/auth/me` intermittently 401'd)

### Tests — **99 test functions** against real Postgres (`bizora_test`)
- `test_profit_loss.py` — pure unit tests for `calculate_profit_loss` (sales − expenses; capital/withdrawals excluded)
- `test_repositories.py` — repository CRUD + profit integration
- `test_transactions_api.py` — POST /transactions contract
- `test_profit_loss_api.py` — profit-loss endpoint contract
- `test_transactions_list_api.py` — GET /transactions history view (ordering + full shape, type/date filters, filter composition, 422s, 404)
- `test_accounts_api.py` / `test_categories_api.py` — accounts & categories CRUD (list, create, 409 duplicates, per-business uniqueness, 422s)
- `test_auth_api.py` — signup/login/me contract (hashing uniqueness, email normalization, expiry, deleted user, missing sub, whitespace name)
- `test_scoping_api.py` — every business endpoint: 401 without/invalid token, foreign business → 404, my-businesses-only, empty for fresh user
- `test_businesses_api.py` — POST /businesses (owner from token, NGN default + normalization, 401/422s, persistence, appears in my businesses)
- `test_assistant_api.py` — assistant with fake LLM client (endpoint contract, prompt construction, context snapshot, 502/503 paths)
- `test_write_commit_timing.py` — **NEW (PR #10):** 5 regression tests calling endpoint functions directly with a real session, asserting each write (signup, business, account, category, transaction) is visible from a SEPARATE session the moment the endpoint returns. `TestClient` can't catch this race (it serializes dependency teardown), so these bypass the client on purpose
- `helpers.py` — shared `auth_headers_for(user)` Bearer-header builder
- `conftest.py` — per-test clean DB (function-scoped schema reset) + shared `business_chain` fixture; **hard-assigns** `DATABASE_URL`/`SECRET_KEY` (safety fix, see §5)

---

## 2. Current state (verified 2026-08-14)

```
✅ 99 test functions (94 + 5 new write-commit-timing regression tests) — count verified
   statically; run the suite where Docker Postgres is available (see below)
✅ alembic check: no drift
✅ Frontend builds (React + Vite SPA, npm run build green)
✅ Default business currency: NGN (Naira)
✅ PRs #1–#10 MERGED — Postgres, finance loop, auth, businesses CRUD,
   AI assistant, web app, chat panel, create-business form, record forms,
   write-commit timing fix — all on main
⚠️ Action item: add OpenAI billing credits for live AI answers (§6)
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

# Run the frontend (dev server on :5173, proxies /api to :8000)
cd frontend && npm install && npm run dev

# DB (Docker): meet-postgres (user/pass meet/meet, db bizora / bizora_test)
docker exec meet-postgres psql -U meet -d bizora
```

---

## 3. What we are yet to achieve

### Finance Tracker completion (immediate)
- [x] **GET /transactions** with filtering (type, date range) — done in TDD cycle 4
- [x] **Accounts CRUD** (GET/POST per business) — done in TDD cycle 5
- [x] **Categories CRUD** (GET/POST per business, 409 duplicates) — done in TDD cycle 5
- [x] **Businesses CRUD** — POST /businesses (PR #4 merged); GET is auth-scoped "my businesses"; default currency NGN
- [x] **Record-transactions UI** — sale/expense/capital/withdrawal form on the business page (PR #9 merged); accounts + categories forms too
- [ ] **Pagination** for GET /transactions (limit/offset or cursor) when a business has thousands of transactions
- [ ] **Account/category names in transaction responses** — the API still returns raw UUIDs; the UI works around it client-side (category names looked up locally, accounts not shown in the table at all). Friendlier history would include names server-side
- [ ] Currency formatting / reporting endpoints (period-based profit/loss)

### Core platform (the product vision)
- [x] **Authentication (JWT)** — done (sessions A + B, §5): signup/login/me + every endpoint scoped to the owner
- [x] **AI Business Assistant** — done (§6): POST /businesses/{id}/assistant, gpt-4o-mini, no RAG for MVP
- [x] **Frontend (React + Vite)** — done: auth, dashboard, business views, chat panel, create-business form, record forms (PRs #6–#10)
- [ ] **AI Business Insights** — computed from Finance Tracker data + LLM
- [ ] **Business Learning Hub** — content + search (Qdrant embeddings, already running)
- [ ] **Business Plan Generator** — LLM-powered

### Engineering quality (keep doing)
- [x] **Merge PRs #1–#10** — foundation, finance loop, auth, businesses CRUD, AI assistant, web app, chat, create form, record forms, write-commit timing — all on main
- [x] Auth-scoped data access — all 8 business endpoints require Bearer + ownership (no leaking between users)
- [x] Write durability before response — explicit `commit()` before return, regression-locked (PR #10)
- [ ] Error handling middleware (consistent error responses, 500 logging)
- [ ] `business_profit` view is NOT in test DB (create_all skips views) — needed if tests query it
- [ ] Suite speed: per-test `drop_all/create_all` fine at 99 tests; revisit at ~150+
- [ ] CI pipeline (run pytest + alembic check on push)

---

## 4. Plan — next session (recommended order)

1. ~~TDD cycles 1–5~~ — done: finance loop complete
2. ~~PRs #1–#7~~ — merged (foundation, finance, auth, businesses CRUD, AI assistant, web app, chat)
3. ~~Authentication sessions A + B~~ — done (§5)
4. ~~AI Business Assistant~~ — done (§6)
5. ~~Web app~~ — done: auth, dashboard, business views, chat (PRs #6–#7)
6. ~~PR #8~~ — merged: create-business form + NGN default
7. ~~Record-transactions UI (PR #9) + write-commit timing fix (PR #10)~~ — merged: the Finance Tracker is fully clickable
8. **Then:** pagination + names in history, error-handling middleware, CI — then AI Insights / Learning Hub / Plan Generator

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

**Tests:** `test_auth_api.py` (17) + `test_scoping_api.py` (9) — auth-scoped; **99 total today**. **Out of MVP scope (noted, not built):** password reset, refresh tokens, email verification.

---

## 6. AI Business Assistant — DONE (PR #5, merged)

**Provider:** OpenAI `gpt-4o-mini` (chosen via Gravity Index research). Deps: `openai` (SDK v3). Env: `OPENAI_API_KEY` (gitignored, local `.env`) + `ASSISTANT_MODEL` in `.env.example`.

**Design decisions that shipped:**
- **No RAG for the MVP** — a business's finance data is small; full-context injection beats retrieval. Embeddings + Qdrant when the context outgrows the prompt window.
- **Injectable client** (`_llm_client` FastAPI dependency) — tests fake it; the suite never calls the real API or needs a key.
- **Failure handling:** provider outage (quota/rate-limit/network) → clean **502** (never a raw 500 leaking provider internals, test-locked); missing key → **503**.

**Live finding:** the API key works but the OpenAI account has **no billing credits** (`429 insufficient_quota`) — add credits at platform.openai.com/settings/organization/billing for real answers; the web chat panel already renders the graceful 502.

---

## Next session: where we left off

Bizora is **fully clickable end-to-end**: sign up → create a business (dashboard form) → open it → record accounts, categories, and **transactions** (sale/expense/capital/withdrawal) → profit/loss cards update instantly → transactions history with filters → **Ask Bizora chat panel**. Writes are durable before the API responds (no signup→/auth/me race). **99 test functions** in the suite; frontend builds; default currency **NGN**; PRs #1–#10 merged and `main` is in sync.
**Immediate steps:** (1) pagination for `GET /transactions` + account/category names in transaction responses (UI currently shows UUIDs, resolved client-side), (2) error-handling middleware, (3) CI pipeline (pytest + alembic check on push) — then AI Insights / Learning Hub / Plan Generator.
**Open action item:** add OpenAI billing credits so the assistant answers for real.

*Tips:* debug the *test's data* before the endpoint when tests fail mysteriously (fixture-unpacking bug cost us time) · when a review flags something, write a test for the fix first.
