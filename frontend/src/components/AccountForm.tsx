import { useState, type FormEvent } from 'react'
import { ApiError, api } from '../api'

interface Props {
  businessId: string
  onCreated: () => void
}

export default function AccountForm({ businessId, onCreated }: Props) {
  const [name, setName] = useState('')
  const [type, setType] = useState('cash')
  const [opening, setOpening] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (!name.trim() || busy) return
    setError(null)
    setBusy(true)
    try {
      await api.createAccount(businessId, {
        name: name.trim(),
        type,
        opening_balance_cents: opening ? Math.round(parseFloat(opening) * 100) : 0,
      })
      setName('')
      setOpening('')
      onCreated()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="stack-form">
      <label>
        Account name
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Bank, Cash" required />
      </label>
      <label>
        Type
        <select value={type} onChange={(e) => setType(e.target.value)}>
          <option value="cash">Cash</option>
          <option value="bank">Bank</option>
          <option value="other">Other</option>
        </select>
      </label>
      <label>
        Opening balance <span className="muted">(optional)</span>
        <input
          type="number"
          min="0"
          step="0.01"
          value={opening}
          onChange={(e) => setOpening(e.target.value)}
          placeholder="0.00"
        />
      </label>
      {error && <p className="error">{error}</p>}
      <button type="submit" disabled={busy || name.trim() === ''}>
        {busy ? 'Adding…' : 'Add account'}
      </button>
    </form>
  )
}
