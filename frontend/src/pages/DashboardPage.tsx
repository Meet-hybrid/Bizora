import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, api } from '../api'
import { useAuth } from '../auth'
import type { Business } from '../types'

export default function DashboardPage() {
  const { user, logout } = useAuth()
  const [businesses, setBusinesses] = useState<Business[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  const [name, setName] = useState('')
  const [currency, setCurrency] = useState('')
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState<string | null>(null)

  const load = useCallback(() => {
    setError(null)
    api
      .businesses()
      .then(setBusinesses)
      .catch((e) => setError(e instanceof Error ? e.message : 'Failed to load businesses'))
  }, [])

  useEffect(load, [load])

  const create = async (e: FormEvent) => {
    e.preventDefault()
    if (!name.trim() || creating) return
    setCreateError(null)
    setCreating(true)
    try {
      await api.createBusiness(name.trim(), currency.trim() || undefined)
      setName('')
      setCurrency('')
      load() // refresh the list so the new business appears immediately
    } catch (err) {
      setCreateError(err instanceof ApiError ? err.message : 'Something went wrong')
    } finally {
      setCreating(false)
    }
  }

  return (
    <div className="page">
      <header className="topbar">
        <strong className="brand">Bizora</strong>
        <span className="muted">{user?.email}</span>
        <button className="ghost" onClick={logout}>
          Log out
        </button>
      </header>

      <div className="create-card">
        <h3>Create a business</h3>
        <form onSubmit={create} className="inline-form">
          <label>
            Name
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. My Coffee Shop"
              required
              maxLength={255}
            />
          </label>
          <label>
            Currency <span className="muted">(default USD)</span>
            <input
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
              placeholder="USD"
              maxLength={3}
            />
          </label>
          <button type="submit" disabled={creating || name.trim() === ''}>
            {creating ? 'Creating…' : 'Create'}
          </button>
        </form>
        {createError && <p className="error">{createError}</p>}
      </div>

      <h2>Your businesses</h2>
      {error && <p className="error">{error}</p>}
      {businesses === null ? (
        <p>Loading…</p>
      ) : businesses.length === 0 ? (
        <p className="muted">No businesses yet — create your first one above.</p>
      ) : (
        <ul className="list">
          {businesses.map((b) => (
            <li key={b.id}>
              <Link to={`/businesses/${b.id}`} className="row">
                <span className="row-main">{b.name}</span>
                <span className="muted">{b.currency}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
