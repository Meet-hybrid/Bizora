// Mirror of the backend API response shapes (backend/src/presentation/schemas.py).
// Keep in sync when the API changes.

export interface User {
  id: string
  email: string
  name: string | null
  created_at: string
}

export interface TokenOut {
  access_token: string
  token_type: string
}

export interface Business {
  id: string
  owner_id: string
  name: string
  currency: string
  created_at: string
}

export type AccountType = 'cash' | 'bank' | 'other'

export interface Account {
  id: string
  business_id: string
  name: string
  type: AccountType
  opening_balance_cents: number
  created_at: string
}

export type CategoryKind = 'income' | 'expense'

export interface Category {
  id: string
  business_id: string
  name: string
  kind: CategoryKind
  created_at: string
}

export type TransactionType = 'sale' | 'expense' | 'capital' | 'withdrawal'

export interface Transaction {
  id: string
  business_id: string
  account_id: string
  category_id: string | null
  type: TransactionType
  amount_cents: number
  currency: string
  occurred_at: string
  description: string | null
  created_at: string
}

export interface ProfitLoss {
  sales_cents: number
  expenses_cents: number
  profit_cents: number
}

export interface AssistantOut {
  reply: string
}
