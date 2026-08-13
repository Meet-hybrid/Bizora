import { useState, type FormEvent } from 'react'
import { ApiError, api } from '../api'

interface Message {
  role: 'user' | 'assistant'
  content: string
}

/**
 * Ask Bizora about a business. Each question is a fresh call to
 * POST /businesses/{id}/assistant — the backend injects the business's
 * real finance data into the prompt (stateless single-turn for the MVP).
 */
export default function AssistantPanel({ businessId }: { businessId: string }) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const send = async (e: FormEvent) => {
    e.preventDefault()
    const question = input.trim()
    if (!question || busy) return

    setError(null)
    setMessages((prev) => [...prev, { role: 'user', content: question }])
    setInput('')
    setBusy(true)
    try {
      const res = await api.assistant(businessId, question)
      setMessages((prev) => [...prev, { role: 'assistant', content: res.reply }])
    } catch (err) {
      // e.g. 502 "AI service temporarily unavailable" (quota/outage) or 401
      setError(err instanceof ApiError ? err.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="chat">
      <h3>Ask Bizora</h3>
      <div className="chat-log">
        {messages.length === 0 && !busy && (
          <p className="muted">
            Ask about your numbers — profit, expenses, where the money went.
          </p>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`chat-msg chat-${m.role}`}>
            {m.content}
          </div>
        ))}
        {busy && <p className="muted">Bizora is thinking…</p>}
      </div>
      {error && <p className="error">{error}</p>}
      <form onSubmit={send} className="chat-form">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="e.g. How is my business doing?"
          disabled={busy}
        />
        <button type="submit" disabled={busy || input.trim() === ''}>
          Ask
        </button>
      </form>
    </section>
  )
}
