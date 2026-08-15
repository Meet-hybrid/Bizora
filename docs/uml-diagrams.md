# Bizora — UML Diagrams (Class, Use Case, Activity)

Hand-drawn-style diagrams for the current app — every class and flow below
matches what is actually merged on `main` (PRs #1–#10). Nothing invented.

**Files you can use right away (no code, no pasting):**

| Diagram | Editable file (draw.io format) |
|---|---|
| Class diagram | `docs/diagrams/class-diagram.drawio` |
| Use case diagram | `docs/diagrams/usecase-diagram.drawio` |
| Activity diagram | `docs/diagrams/activity-diagram.drawio` |

**How to open & edit them in Lark (Feishu):**

1. **Lark Boards (the file route):** open a **Board** (画板) → click **⋯
   (More) → Import** → select the `.drawio` file. It lands on the board as a
   fully **editable** diagram — move shapes, change labels, drag connectors.
   Lark's own help notes that for diagram imports *only draw.io format is
   supported* — so this file type is exactly what Lark edits natively.
2. **Lark pages (the built-in editor):** on a page, click **+ → Flowchart /
   UML diagram** — Lark opens an embedded draw.io editor. Draw there, or open
   a `.drawio` file in the same editor style from any draw.io app.
3. **Anywhere else:** the files also open in the draw.io desktop app or
   app.diagrams.net if you ever want to edit outside Lark.
4. **Regenerate:** the class and use case files are emitted by
   `scripts/gen_uml_diagrams.py` (positions match the code on `main`) — tweak
   it and re-run `python scripts/gen_uml_diagrams.py`. The **activity diagram
   is now hand-maintained** (its colors were stripped by hand in Lark) and is
   deliberately *not* regenerated — edit it directly in Lark/draw.io.

Optional: the `` ```mermaid `` blocks in §1–§3 are plain-text versions of the
same diagrams — they render in Lark Docs via the **Mermaid add-on** if you
want a text-editable copy, but the `.drawio` files are the main way to edit.

> All three diagrams are intentionally simple: only the domain model, one
> actor, and the core clickable flow. Infrastructure (repositories, auth
> internals, the React app) is left out on purpose to keep the drawings readable.

---

## 1. Class Diagram — Domain Model

The five tables behind the Finance Tracker. Money is stored as **integer cents**
(`BigInteger`) to avoid floating-point drift — `amount_cents`, not `amount`.
Every row is a UUID; ownership always flows down from `User`.

The multiplicities are written right on the lines (`1`, `*`, `0..1`) — no
legend to cross-reference. `id` and `created_at` are left off every box for
brevity: **every table has `UUID id` (primary key) and `datetime created_at`**,
as noted on the diagram itself.

```mermaid
classDiagram
    class User {
        +str email
        +str name
        +str hashed_password
    }
    class Business {
        +UUID owner_id
        +str name
        +str currency
    }
    class Account {
        +UUID business_id
        +str name
        +AccountType type
        +int opening_balance_cents
    }
    class Category {
        +UUID business_id
        +str name
        +CategoryKind kind
    }
    class Transaction {
        +UUID business_id
        +UUID account_id
        +UUID category_id
        +TransactionType type
        +int amount_cents
        +str currency
        +datetime occurred_at
        +str description
    }

    User "1" --> "*" Business : owns
    Business "1" --> "*" Account : has
    Business "1" --> "*" Category : has
    Business "1" --> "*" Transaction : records
    Account "1" --> "*" Transaction : goes through
    Category "0..1" --> "*" Transaction : classifies
```

**Notes (read this, it's the interesting part):**

- **Deleting a business** removes its accounts, categories, and transactions
  (`ON DELETE CASCADE`). Deleting an account removes its transactions too.
- **Categories are optional on transactions** (`category_id` is nullable, and
  `ON DELETE SET NULL`) — a capital deposit or owner withdrawal has no
  category; only sales and expenses do.
- **`type` on Account:** `cash | bank | other`.
- **`kind` on Category:** `income | expense` — the UI filters categories by
  kind, so a sale can only pick an income category.
- **`type` on Transaction:** `sale | expense | capital | withdrawal`.
- **A business can't have two categories with the same name** (unique
  constraint on `business_id + name`) — the API returns 409 if you try.
- `currency` defaults to **NGN** (Naira) when a business is created.

---

## 2. Use Case Diagram — Business Owner

One actor, one system boundary. Everything inside requires the owner to be
signed in first — the API enforces this on every business endpoint (missing or
foreign business → single 404, no peeking at other people's data).

The nine use cases are grouped into three clusters to make the picture easier
to scan: **Setup** (get signed in and create a business), **Finance** (manage
accounts & categories, record and review transactions), and **AI guidance**
(ask the assistant).

```mermaid
flowchart LR
    Owner([Business Owner])

    subgraph Setup["Setup"]
        UC1["Sign up / Log in"]
        UC2["Create a business"]
        UC3["List businesses"]
    end

    subgraph Finance["Finance"]
        UC4["Manage accounts"]
        UC5["Manage categories"]
        UC6["Record a transaction"]
        UC7["View profit & loss"]
        UC8["View transaction history"]
    end

    subgraph AI["AI guidance"]
        UC9["Ask Bizora"]
    end

    Owner --- UC1
    Owner --- UC2
    Owner --- UC3
    Owner --- UC4
    Owner --- UC5
    Owner --- UC6
    Owner --- UC7
    Owner --- UC8
    Owner --- UC9
```

**Notes:**

- UC2–UC9 all **require UC1 first** (authentication) — drawn as plain lines to
  keep the picture clean, but in the code every one of them is behind a JWT
  bearer token.
- UC7 and UC8 read the same data UC6 writes: record a sale, and the profit/loss
  cards update instantly.
- UC9 is the "mentor" part — the assistant sees the business's real numbers
  (profit/loss, accounts, categories, recent transactions) before answering.

---

## 3. Activity Flow Diagram — Recording a Transaction

The core loop of the app: sign in, open a business, record a sale or expense,
and watch the numbers move. This is the exact flow a user clicks through.

The `.drawio` file is the hand-edited version: colors were stripped for a
clean monochrome look, so start/end, actions, and the decision are told apart
by shape alone (rounded pill / rectangle / diamond).

```mermaid
flowchart TD
    A([Start]) --> B["Sign in (or sign up)"]
    B --> C["Open a business"]
    C --> D["Choose type: sale / expense / capital / withdrawal"]
    D --> E["Fill in amount, account, date<br/>(category only for sale or expense)"]
    E --> F{"Input valid?<br/>amount &gt; 0, account chosen"}
    F -- "No" --> G["Show error on the form"]
    G --> E
    F -- "Yes" --> H["Save transaction to the database"]
    H --> I["Profit & loss cards and history refresh"]
    I --> J([End])
```

**Notes:**

- The **validity check** (`F`) is a real thing: the form rejects a zero or
  negative amount and a missing account before it ever calls the API; the API
  enforces the same rules again (422 if they sneak through).
- **"Save transaction" happens before the response is sent** — a recent bug
  made writes race the response (signup → login immediately could 401). Fixed
  with an explicit commit and locked in with regression tests.
- The loop `E → F → G → E` is the only repeatable part — everything else is a
  straight line, on purpose.

---

## What's deliberately not drawn

- **Repositories / services / presentation layers** — implementation detail;
  the class diagram shows the five domain tables that actually matter.
- **The React frontend** — it's a thin client over the API, and the activity
  diagram already shows the user's journey through it.
- **Auth internals** (Argon2id hashing, JWT expiry) — one "Sign in" box covers
  it; the details live in `docs/PROGRESS.md` §5 if you want them.
