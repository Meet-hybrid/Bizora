// API client: typed wrappers around fetch for the Bizora backend.
// All paths are same-origin /api/* — the Vite dev server proxies them to
// the FastAPI backend (see vite.config.ts).

import type {
  AssistantOut,
  Business,
  ProfitLoss,
  TokenOut,
  Transaction,
  User,
  Account,
  Category,
} from './types'

const TOKEN_KEY = 'bizora_token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  const token = getToken()
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(path, { ...options, headers })

  if (!res.ok) {
    // Backend errors are {detail: string} — surface the human-readable part.
    let message = `Request failed (${res.status})`
    try {
      const body = await res.json()
      if (typeof body?.detail === 'string') message = body.detail
      else if (body?.detail) message = JSON.stringify(body.detail)
    } catch {
      // non-JSON body; keep the generic message
    }
    throw new ApiError(res.status, message)
  }

  return res.json() as Promise<T>
}

export const api = {
  signup: (email: string, password: string, name?: string) =>
    request<TokenOut>('/api/auth/signup', {
      method: 'POST',
      body: JSON.stringify({ email, password, name }),
    }),

  login: (email: string, password: string) =>
    request<TokenOut>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  me: () => request<User>('/api/auth/me'),

  businesses: () => request<Business[]>('/api/businesses'),

  createBusiness: (name: string, currency?: string) =>
    request<Business>('/api/businesses', {
      method: 'POST',
      body: JSON.stringify({ name, currency }),
    }),


  transactions: (businessId: string) =>
    request<Transaction[]>(`/api/businesses/${businessId}/transactions`),

  profitLoss: (businessId: string) =>
    request<ProfitLoss>(`/api/businesses/${businessId}/profit-loss`),

  accounts: (businessId: string) =>
    request<Account[]>(`/api/businesses/${businessId}/accounts`),

  createAccount: (businessId: string, body: { name: string; type: string; opening_balance_cents?: number }) =>
    request<Account>(`/api/businesses/${businessId}/accounts`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  categories: (businessId: string) =>
    request<Category[]>(`/api/businesses/${businessId}/categories`),

  createCategory: (businessId: string, body: { name: string; kind: string }) =>
    request<Category>(`/api/businesses/${businessId}/categories`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  createTransaction: (body: {
    business_id: string
    account_id: string
    category_id?: string | null
    type: string
    amount_cents: number
    currency: string
    occurred_at: string
    description?: string
  }) =>
    request<Transaction>('/api/transactions', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  assistant: (businessId: string, message: string) =>
    request<AssistantOut>(`/api/businesses/${businessId}/assistant`, {
      method: 'POST',
      body: JSON.stringify({ message }),
    }),
}
