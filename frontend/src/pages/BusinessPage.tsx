import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import AccountForm from '../components/AccountForm'
import AssistantPanel from '../components/AssistantPanel'
import CategoryForm from '../components/CategoryForm'
import TransactionForm from '../components/TransactionForm'
import { formatDate, formatMoney, titleCase } from '../money'
import type { Account, Business, Category, ProfitLoss, Transaction } from '../types'

interface BusinessData {
  business: Business
  pl: ProfitLoss
  transactions: Transaction[]
  accounts: Account[]
  categories: Category[]
}

export default function BusinessPage() {
  const { id = '' } = useParams()
  const [data, setData] = useState<BusinessData | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    Promise.all([
      api.businesses(),
      api.profitLoss(id),
      api.transactions(id),
      api.accounts(id),
      api.categories(id),
    ])
      .then(([businesses, pl, transactions, accounts, categories]) => {
        const business = businesses.find((b) => b.id === id)
        if (!business) throw new Error('Business not found')
        setData({ business, pl, transactions, accounts, categories })
        setError(null)
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'Failed to load business'))
  }, [id])

  useEffect(load, [load])

  if (error) {
    return (
      <div className="page">
        <p className="error">{error}</p>
        <Link to="/">← Back to dashboard</Link>
      </div>
    )
  }

  if (!data) {
    return (
      <div className="page">
        <p>Loading…</p>
      </div>
    )
  }

  const { business, pl, transactions, accounts, categories } = data
  const categoryName = (id: string | null) =>
    categories.find((c) => c.id === id)?.name ?? '—'

  return (
    <div className="page">
      <p className="muted">
        <Link to="/">← Dashboard</Link>
      </p>
      <h2>{business.name}</h2>

      <div className="cards">
        <div className="stat">
          <span className="stat-label">Sales</span>
          <span className="stat-value">{formatMoney(pl.sales_cents, business.currency)}</span>
        </div>
        <div className="stat">
          <span className="stat-label">Expenses</span>
          <span className="stat-value">{formatMoney(pl.expenses_cents, business.currency)}</span>
        </div>
        <div className={`stat ${pl.profit_cents < 0 ? 'negative' : ''}`}>
          <span className="stat-label">Profit / Loss</span>
          <span className="stat-value">{formatMoney(pl.profit_cents, business.currency)}</span>
        </div>
      </div>

      <div className="record-card">
        <h3>Record a transaction</h3>
        <p className="muted">
          Record a sale or expense — the profit/loss above updates instantly.
        </p>
        <TransactionForm
          businessId={business.id}
          currency={business.currency}
          accounts={accounts}
          categories={categories}
          onCreated={load}
        />
      </div>

      <div className="two-col">
        <section>
          <h3>Accounts</h3>
          {accounts.length === 0 ? (
            <p className="muted">No accounts yet.</p>
          ) : (
            <ul className="list">
              {accounts.map((a) => (
                <li key={a.id} className="row">
                  <span className="row-main">{a.name}</span>
                  <span className="muted">
                    {titleCase(a.type)} · opening {formatMoney(a.opening_balance_cents, business.currency)}
                  </span>
                </li>
              ))}
            </ul>
          )}
          <div className="side-form">
            <AccountForm businessId={business.id} onCreated={load} />
          </div>
        </section>

        <section>
          <h3>Categories</h3>
          {categories.length === 0 ? (
            <p className="muted">No categories yet.</p>
          ) : (
            <ul className="list">
              {categories.map((c) => (
                <li key={c.id} className="row">
                  <span className="row-main">{c.name}</span>
                  <span className={`kind kind-${c.kind}`}>{c.kind}</span>
                </li>
              ))}
            </ul>
          )}
          <div className="side-form">
            <CategoryForm businessId={business.id} onCreated={load} />
          </div>
        </section>
      </div>

      <AssistantPanel businessId={business.id} />

      <section>
        <h3>Transactions</h3>
        {transactions.length === 0 ? (
          <p className="muted">No transactions yet.</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Type</th>
                <th>Category</th>
                <th>Description</th>
                <th className="num">Amount</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((t) => (
                <tr key={t.id}>
                  <td>{formatDate(t.occurred_at)}</td>
                  <td>{titleCase(t.type)}</td>
                  <td>{categoryName(t.category_id)}</td>
                  <td className="muted">{t.description ?? '—'}</td>
                  <td className="num">{formatMoney(t.amount_cents, business.currency)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  )
}
