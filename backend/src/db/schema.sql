-- Bizora MySQL schema (MVP)
-- Money stored as integer minor-units (cents/kobo) in amount_cents/opening_balance_cents

SET NAMES utf8mb4;

CREATE TABLE users (
  id CHAR(36) NOT NULL PRIMARY KEY,
  email VARCHAR(320) NOT NULL UNIQUE,
  name VARCHAR(200),
  hashed_password VARCHAR(255),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE businesses (
  id CHAR(36) NOT NULL PRIMARY KEY,
  owner_id CHAR(36) NOT NULL,
  name VARCHAR(255) NOT NULL,
  currency CHAR(3) NOT NULL DEFAULT 'USD',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_business_owner FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE accounts (
  id CHAR(36) NOT NULL PRIMARY KEY,
  business_id CHAR(36) NOT NULL,
  name VARCHAR(255) NOT NULL,
  type ENUM('cash','bank','other') NOT NULL DEFAULT 'other',
  opening_balance_cents BIGINT NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_account_business FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE categories (
  id CHAR(36) NOT NULL PRIMARY KEY,
  business_id CHAR(36) NOT NULL,
  name VARCHAR(255) NOT NULL,
  kind ENUM('income','expense') NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_category_business FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE,
  UNIQUE KEY uq_category_business_name (business_id, name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE transactions (
  id CHAR(36) NOT NULL PRIMARY KEY,
  business_id CHAR(36) NOT NULL,
  account_id CHAR(36) NOT NULL,
  category_id CHAR(36) DEFAULT NULL,
  type ENUM('sale','expense','capital','withdrawal') NOT NULL,
  amount_cents BIGINT NOT NULL,
  currency CHAR(3) NOT NULL,
  occurred_at DATETIME NOT NULL,
  description TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_tx_business FOREIGN KEY (business_id) REFERENCES businesses(id) ON DELETE CASCADE,
  CONSTRAINT fk_tx_account FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE,
  CONSTRAINT fk_tx_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
  INDEX idx_business_occurred_at (business_id, occurred_at),
  INDEX idx_business_type (business_id, type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Useful view to quickly compute profit per business (in cents)
CREATE OR REPLACE VIEW business_profit AS
SELECT
  business_id,
  COALESCE(SUM(CASE WHEN type = 'sale' THEN amount_cents ELSE 0 END),0) AS sales_cents,
  COALESCE(SUM(CASE WHEN type = 'expense' THEN amount_cents ELSE 0 END),0) AS expenses_cents,
  (COALESCE(SUM(CASE WHEN type = 'sale' THEN amount_cents ELSE 0 END),0) - COALESCE(SUM(CASE WHEN type = 'expense' THEN amount_cents ELSE 0 END),0)) AS profit_cents
FROM transactions
GROUP BY business_id;
