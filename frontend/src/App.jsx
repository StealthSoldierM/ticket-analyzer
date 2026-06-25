import { useEffect, useState } from 'react'

// API base URL is set at build time via VITE_API_BASE_URL. The default
// '/api' works with the Nginx reverse-proxy in production and with
// Vite's dev proxy. Override VITE_API_BASE_URL only if bypassing the
// reverse-proxy.
const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'

export default function App() {
  const [tickets, setTickets] = useState([])
  const [title, setTitle] = useState('')
  const [message, setMessage] = useState('')
  const [category, setCategory] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [health, setHealth] = useState(null)

  async function loadTickets() {
    try {
      const res = await fetch(`${API_BASE}/tickets`)
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      setTickets(await res.json())
    } catch (e) {
      setError(`Failed to load tickets: ${e.message}`)
    }
  }

  async function checkHealth() {
    try {
      const res = await fetch(`${API_BASE}/health`)
      const data = await res.json()
      setHealth(data.status || 'unknown')
    } catch {
      setHealth('unreachable')
    }
  }

  useEffect(() => {
    checkHealth()
    loadTickets()
  }, [])

  async function onSubmit(e) {
    e.preventDefault()
    if (!title.trim() || !message.trim()) return
    setSubmitting(true)
    setError(null)
    try {
      const res = await fetch(`${API_BASE}/tickets`, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({
          title: title.trim(),
          message: message.trim(),
          category: category.trim() || null,
        }),
      })
      if (!res.ok) {
        const body = await res.text()
        throw new Error(`HTTP ${res.status}: ${body}`)
      }
      setTitle('')
      setMessage('')
      setCategory('')
      await loadTickets()
    } catch (e) {
      setError(e.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="page">
      <header>
        <h1>Ticket Analyzer</h1>
        <span className={`health health-${health}`}>
          backend: {health ?? 'checking…'}
        </span>
      </header>

      <form onSubmit={onSubmit} className="card">
        <label>
          Title
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Lab VM issue"
            required
          />
        </label>
        <label>
          Message
          <textarea
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Describe the issue…"
            rows={4}
            required
          />
        </label>
        <label>
          Category (optional)
          <input
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            placeholder="lab"
          />
        </label>
        <button type="submit" disabled={submitting}>
          {submitting ? 'Analyzing…' : 'Submit ticket'}
        </button>
        {error && <p className="error">{error}</p>}
      </form>

      <section>
        <h2>Recent tickets</h2>
        {tickets.length === 0 ? (
          <p className="muted">No tickets yet — submit one above.</p>
        ) : (
          <ul className="tickets">
            {tickets.map((t) => (
              <li key={t.id} className="card">
                <div className="ticket-head">
                  <strong>#{t.id} {t.title}</strong>
                  <span className={`tag tag-${t.sentiment.toLowerCase()}`}>
                    {t.sentiment} · {(t.confidence * 100).toFixed(1)}%
                  </span>
                </div>
                <time>{new Date(t.created_at).toLocaleString()}</time>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
