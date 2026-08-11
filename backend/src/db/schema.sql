-- Bizora PostgreSQL schema (reference — the Alembic migration is the source of truth)
-- Money stored as integer minor-units (cents/kobo) in amount_cents/opening_balance_cents
--
-- NOTE: this file mirrors the initial Alembic migration exactly (backend/migrations/versions).
-- id/type/currency/opening_balance defaults are applied client-side by the ORM
-- (domain/models.py), so they intentionally have no server-side DEFAULT here.

-- Enum types (created by Alembic; shown here for reference)
CREATE TYPE account_type AS ENUM ('cash', 'bank', 'other');
CREATE TYPE category_kind AS ENUM ('income', 'expense');
CREATE TYPE transaction_type AS ENUM ('sale', 'expense', 'capital', 'withdrawal');

CREATE TABLE users (
  id              UUID        NOT NULL PRIMARY KEY,
  email           VARCHAR(320) NOT NULL UNIQUE,
  name            VARCHAR(200),
  hashed_password VARCHAR(255),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE businesses (
  id         UUID        NOT NULL PRIMARY KEY,
  owner_id   UUID        NOT NULL,
  name       VARCHAR(255) NOT NULL,
  currency   CHAR(3)     NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT fk_business_owner FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE accounts (
  id                    UUID        NOT NULL PRIMARY KEY,
  business_id           UUID        NOT NULL,
  name                  VARCHAR(255) NOT NULL,
  type                  account_type NOT NULL,
  opening_balance_cents BIGINT      NOT NULL,
  created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT fk_account_business FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
);

CREATE TABLE categories (
  id          UUID         NOT NULL PRIMARY KEY,
  business_id UUID         NOT NULL,
  name        VARCHAR(255) NOT NULL,
  kind        category_kind NOT NULL,
  created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
  CONSTRAINT fk_category_business FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE,
  CONSTRAINT uq_category_business_name UNIQUE (business_id, name)
);

CREATE TABLE transactions (
  id           UUID            NOT NULL PRIMARY KEY,
  business_id  UUID            NOT NULL,
  account_id   UUID            NOT NULL,
  category_id  UUID,
  type         transaction_type NOT NULL,
  amount_cents BIGINT          NOT NULL,
  currency     CHAR(3)         NOT NULL,
  occurred_at  TIMESTAMPTZ     NOT NULL,
  description  TEXT,
  created_at   TIMESTAMPTZ     NOT NULL DEFAULT now(),
  CONSTRAINT fk_tx_business FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE,
  CONSTRAINT fk_tx_account  FOREIGN KEY (account_id)  REFERENCES accounts(id)  ON DELETE CASCADE,
  CONSTRAINT fk_tx_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
);

CREATE INDEX idx_business_occurred_at ON transactions (business_id, occurred_at);
CREATE INDEX idx_business_type       ON transactions (business_id, type);

-- Useful view to quickly compute profit per business (in cents)
CREATE OR REPLACE VIEW business_profit AS
SELECT
  business_id,
  COALESCE(SUM(CASE WHEN type = 'sale' THEN amount_cents ELSE 0 END), 0) AS sales_cents,
  COALESCE(SUM(CASE WHEN type = 'expense' THEN amount_cents ELSE 0 END), 0) AS expenses_cents,
  (COALESCE(SUM(CASE WHEN type = 'sale' THEN amount_cents ELSE 0 END), 0)
   - COALESCE(SUM(CASE WHEN type = 'expense' THEN amount_cents ELSE 0 END), 0)) AS profit_cents
FROM transactions
GROUP BY business_id;
