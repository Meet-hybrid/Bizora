import { useState, type FormEvent } from 'react'
import { ApiError, api } from '../api'

interface Props {
  businessId: string
  onCreated: () => void
}

export default function CategoryForm({ businessId, onCreated }: Props) {
  const [name, setName] = useState('')
  const [kind, setKind] = useState('income')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (!name.trim() || busy) return
    setError(null)
    setBusy(true)
    try {
      await api.createCategory(businessId, { name: name.trim(), kind })
      setName('')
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
        Category name
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Rent, Sales" required />
      </label>
      <label>
        Kind
        <select value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="income">Income</option>
          <option value="expense">Expense</option>
        </select>
      </label>
      {error && <p className="error">{error}</p>}
      <button type="submit" disabled={busy || name.trim() === ''}>
        {busy ? 'Adding…' : 'Add category'}
      </button>
    </form>
  )
}
