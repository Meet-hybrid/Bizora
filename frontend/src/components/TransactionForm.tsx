import { useState, type FormEvent } from 'react'
import { ApiError, api } from '../api'
import { titleCase } from '../money'
import type { Account, Category, TransactionType } from '../types'

interface Props {
  businessId: string
  currency: string
  accounts: Account[]
  categories: Category[]
  onCreated: () => void
}

const TYPES: TransactionType[] = ['sale', 'expense', 'capital', 'withdrawal']

function toLocalInputValue(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export default function TransactionForm({
  businessId,
  currency,
  accounts,
  categories,
  onCreated,
}: Props) {
  const [type, setType] = useState<TransactionType>('sale')
  const [amount, setAmount] = useState('')
  const [accountId, setAccountId] = useState('')
  const [categoryId, setCategoryId] = useState('')
  const [occurredAt, setOccurredAt] = useState(() => toLocalInputValue(new Date()))
  const [description, setDescription] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Sales take income categories, expenses take expense categories; capital
  // and withdrawals are owner money movements and carry no category.
  const isSaleOrExpense = type === 'sale' || type === 'expense'
  const categoryOptions = categories.filter((c) =>
    type === 'sale' ? c.kind === 'income' : c.kind === 'expense',
  )

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    const cents = Math.round(parseFloat(amount) * 100)
    if (!Number.isFinite(cents) || cents <= 0) {
      setError('Enter an amount greater than zero')
      return
    }
    if (!accountId) {
      setError('Pick the account the money went into/out of')
      return
    }
    if (busy) return
    setError(null)
    setBusy(true)
    try {
      await api.createTransaction({
        business_id: businessId,
        account_id: accountId,
        category_id: isSaleOrExpense && categoryId ? categoryId : null,
        type,
        amount_cents: cents,
        currency,
        occurred_at: new Date(occurredAt).toISOString(), // local input -> tz-aware UTC
        description: description.trim() || undefined,
      })
      setAmount('')
      setCategoryId('')
      setDescription('')
      onCreated()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="tx-form">
      <div className="tx-grid">
        <label>
          Type
          <select value={type} onChange={(e) => setType(e.target.value as TransactionType)}>
            {TYPES.map((t) => (
              <option key={t} value={t}>
                {titleCase(t)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Amount <span className="muted">({currency})</span>
          <input
            type="number"
            min="0"
            step="0.01"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            placeholder="0.00"
            required
          />
        </label>
        <label>
          Account
          <select value={accountId} onChange={(e) => setAccountId(e.target.value)} required>
            <option value="">— choose account —</option>
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
        </label>
        {isSaleOrExpense && (
          <label>
            Category
            <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
              <option value="">— none —</option>
              {categoryOptions.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
        )}
        <label>
          Date &amp; time
          <input
            type="datetime-local"
            value={occurredAt}
            onChange={(e) => setOccurredAt(e.target.value)}
            required
          />
        </label>
        <label>
          Description <span className="muted">(optional)</span>
          <input
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="e.g. Walk-in sale"
          />
        </label>
      </div>
      {error && <p className="error">{error}</p>}
      <button type="submit" disabled={busy}>
        {busy ? 'Recording…' : 'Record transaction'}
      </button>
    </form>
  )
}
