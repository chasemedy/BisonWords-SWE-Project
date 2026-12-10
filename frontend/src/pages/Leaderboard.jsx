import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import { useCategories } from '../lib/useCategories'

const MODES = [
  ['all', 'Overall'],
  ['daily', 'Daily'],
  ['solitaire', 'Solitaire'],
  ['challenge', 'Challenge'],
  ['multiplayer', 'Multiplayer'],
]

export default function Leaderboard() {
  const categories = useCategories()
  const [mode, setMode] = useState('all')
  const [category, setCategory] = useState('')
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const params = new URLSearchParams({ mode })
    if (category) params.set('category', category)
    api
      .get(`/leaderboard/?${params}`)
      .then((d) => {
        setData(d)
        setError('')
      })
      .catch((err) => setError(err.message))
  }, [mode, category])

  const meOffBoard = data?.me && !data.rows.some((r) => r.is_me)

  return (
    <div>
      <div className="page-head">
        <h1>Leaderboard</h1>
        <p className="muted">Points from every finished puzzle. Wins break ties.</p>
      </div>
      <div className="filters">
        <div className="pills" role="tablist" aria-label="Mode">
          {MODES.map(([key, label]) => (
            <button
              type="button"
              role="tab"
              aria-selected={mode === key}
              key={key}
              className={`pill ${mode === key ? 'on' : ''}`}
              onClick={() => setMode(key)}
            >
              {label}
            </button>
          ))}
        </div>
        <select value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Category">
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c.key} value={c.key}>
              {c.label}
            </option>
          ))}
        </select>
      </div>

      {error && <p className="error">{error}</p>}
      {data && data.rows.length === 0 && <p className="muted">Nobody on the board yet.</p>}
      {data && data.rows.length > 0 && (
        <table className="table leaderboard">
          <thead>
            <tr>
              <th>Rank</th>
              <th>Player</th>
              <th>Points</th>
              <th>Wins</th>
              <th>Played</th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((r) => (
              <tr key={r.user_id} className={r.is_me ? 'me' : ''}>
                <td>
                  {r.rank <= 3 ? ['🥇', '🥈', '🥉'][r.rank - 1] : r.rank}
                </td>
                <td>
                  {r.display_name}
                  {r.is_me && ' (you)'}
                </td>
                <td>{r.points}</td>
                <td>{r.wins}</td>
                <td>{r.played}</td>
              </tr>
            ))}
            {meOffBoard && (
              <tr className="me">
                <td>{data.me.rank}</td>
                <td>{data.me.display_name} (you)</td>
                <td>{data.me.points}</td>
                <td>{data.me.wins}</td>
                <td>{data.me.played}</td>
              </tr>
            )}
          </tbody>
        </table>
      )}
    </div>
  )
}
