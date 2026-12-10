import { useEffect, useState } from 'react'
import { useToast } from '../components/Toast'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'

const MODE_LABEL = { solitaire: 'Solitaire', daily: 'Daily', challenge: 'Challenge', multiplayer: 'Multiplayer' }

export default function Profile() {
  const { profile, refreshProfile } = useAuth()
  const push = useToast()
  const [allBadges, setAllBadges] = useState([])
  const [name, setName] = useState(profile.display_name)
  const [colorblind, setColorblind] = useState(() => document.documentElement.classList.contains('cb'))

  useEffect(() => {
    api.get('/badges/').then(setAllBadges).catch(() => {})
    refreshProfile()
  }, [refreshProfile])

  const save = async (e) => {
    e.preventDefault()
    try {
      await api.patch('/me/', { display_name: name })
      await refreshProfile()
      push('Name updated')
    } catch (err) {
      push(err.message, 'error')
    }
  }

  const toggleColors = () => {
    const next = !colorblind
    setColorblind(next)
    document.documentElement.classList.toggle('cb', next)
    localStorage.setItem('bisonwords.cb', next ? '1' : '0')
  }

  const earned = new Map(profile.badges.map((b) => [b.code, b]))
  const winRate = profile.played ? Math.round((profile.wins / profile.played) * 100) : 0

  return (
    <div>
      <div className="page-head">
        <h1>{profile.display_name}</h1>
        <p className="muted">{profile.email}</p>
      </div>

      <div className="stats">
        <div className="stat">
          <b>{profile.total_points}</b>
          <span>points</span>
        </div>
        <div className="stat">
          <b>{profile.played}</b>
          <span>played</span>
        </div>
        <div className="stat">
          <b>{winRate}%</b>
          <span>win rate</span>
        </div>
        <div className="stat">
          <b>{profile.current_streak}</b>
          <span>streak</span>
        </div>
        <div className="stat">
          <b>{profile.best_streak}</b>
          <span>best streak</span>
        </div>
      </div>

      <section className="section">
        <h2>By mode</h2>
        <table className="table">
          <thead>
            <tr>
              <th>Mode</th>
              <th>Played</th>
              <th>Wins</th>
              <th>Points</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(MODE_LABEL).map(([key, label]) => {
              const m = profile.by_mode[key] || { played: 0, wins: 0, points: 0 }
              return (
                <tr key={key}>
                  <td>{label}</td>
                  <td>{m.played}</td>
                  <td>{m.wins}</td>
                  <td>{m.points || 0}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </section>

      <section className="section">
        <h2>
          Badges <span className="muted">({earned.size}/{allBadges.length})</span>
        </h2>
        <div className="badge-grid">
          {allBadges.map((b) => (
            <div key={b.code} className={`badge ${earned.has(b.code) ? 'earned' : ''}`}>
              <div className="badge-icon" aria-hidden="true">
                {earned.has(b.code) ? '★' : '☆'}
              </div>
              <b>{b.name}</b>
              <span>{b.description}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="section two-col">
        <form className="card stack" onSubmit={save}>
          <h2>Display name</h2>
          <input value={name} onChange={(e) => setName(e.target.value)} maxLength={40} aria-label="Display name" />
          <button className="btn">Save</button>
        </form>
        <div className="card stack">
          <h2>Accessibility</h2>
          <label className="check">
            <input type="checkbox" checked={colorblind} onChange={toggleColors} /> High-contrast colors (orange and
            blue instead of green and gold)
          </label>
        </div>
      </section>
    </div>
  )
}
