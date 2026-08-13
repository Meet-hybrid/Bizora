import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import type { Business } from '../types'

export default function DashboardPage() {
  const { user, logout } = useAuth()
  const [businesses, setBusinesses] = useState<Business[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .businesses()
      .then(setBusinesses)
      .catch((e) => setError(e instanceof Error ? e.message : 'Failed to load businesses'))
  }, [])

  return (
    <div className="page">
      <header className="topbar">
        <strong className="brand">Bizora</strong>
        <span className="muted">{user?.email}</span>
        <button className="ghost" onClick={logout}>
          Log out
        </button>
      </header>

      <h2>Your businesses</h2>
      {error && <p className="error">{error}</p>}
      {businesses === null ? (
        <p>Loading…</p>
      ) : businesses.length === 0 ? (
        <p className="muted">
          You have no businesses yet. Creating one from the app is coming soon.
        </p>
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
