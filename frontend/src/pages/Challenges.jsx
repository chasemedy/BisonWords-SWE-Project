import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { useCategories } from '../lib/useCategories'

const STATUS_LABEL = { won: 'Solved', lost: 'Missed', revealed: 'Revealed', active: 'In progress' }

export default function Challenges() {
  const categories = useCategories()
  const [category, setCategory] = useState('')
  const [mine, setMine] = useState(false)
  const [query, setQuery] = useState('')
  const [rows, setRows] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const params = new URLSearchParams()
    if (category) params.set('category', category)
    if (mine) params.set('mine', '1')
    if (query.trim()) params.set('q', query.trim())
    const t = setTimeout(() => {
      api
        .get(`/challenges/?${params}`)
        .then((data) => {
          setRows(data)
          setError('')
        })
        .catch((err) => setError(err.message))
    }, 200)
    return () => clearTimeout(t)
  }, [category, mine, query])

  return (
    <div>
      <div className="page-head split">
        <div>
          <h1>Challenges</h1>
          <p className="muted">Puzzles written by other players. One attempt each, so make it count.</p>
        </div>
        <Link to="/challenges/new" className="btn primary">
          + Create challenge
        </Link>
      </div>

      <div className="filters">
        <input
          type="search"
          placeholder="Search titles"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Search challenges"
        />
        <div className="pills" role="group" aria-label="Filter by category">
          <button type="button" className={`pill ${category === '' ? 'on' : ''}`} onClick={() => setCategory('')}>
            All
          </button>
          {categories.map((c) => (
            <button
              type="button"
              key={c.key}
              className={`pill ${category === c.key ? 'on' : ''}`}
              onClick={() => setCategory(c.key)}
            >
              {c.label}
            </button>
          ))}
        </div>
        <label className="check">
          <input type="checkbox" checked={mine} onChange={(e) => setMine(e.target.checked)} /> Only mine
        </label>
      </div>

      {error && <p className="error">{error}</p>}
      {rows === null && !error && <p className="muted">Loading…</p>}
      {rows?.length === 0 && (
        <div className="empty">
          <p>No challenges here yet.</p>
          <Link to="/challenges/new">Write the first one</Link>
        </div>
      )}

      <div className="challenge-list">
        {rows?.map((c) => (
          <Link key={c.id} to={`/challenges/${c.id}`} className="challenge-card">
            <div className="cc-top">
              <span className="chip">{c.category_label}</span>
              {c.is_creator && <span className="chip mine">Yours</span>}
              {c.my_status && <span className={`chip st-${c.my_status}`}>{STATUS_LABEL[c.my_status]}</span>}
            </div>
            <h3>{c.title}</h3>
            <p className="muted">
              {c.word_length} letters · {c.max_attempts} attempts
              {c.clue_count > 0 && ` · ${c.clue_count} clue${c.clue_count > 1 ? 's' : ''}`}
            </p>
            <p className="fine">
              by {c.creator} · {c.solves}/{c.plays} solved
            </p>
          </Link>
        ))}
      </div>
    </div>
  )
}
