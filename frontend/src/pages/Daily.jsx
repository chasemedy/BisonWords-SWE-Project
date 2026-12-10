import { useCallback, useEffect, useState } from 'react'
import GameView from '../components/GameView'
import { useToast } from '../components/Toast'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'

function Distribution({ summary }) {
  const max = Math.max(1, ...summary.distribution.map((d) => d.count))
  return (
    <div className="distribution">
      <h3>Today across BisonWords</h3>
      <p className="muted">
        {summary.solved} of {summary.players} players solved it
      </p>
      {summary.distribution.length === 0 && <p className="muted">No solves yet. Be the first.</p>}
      {summary.distribution.map((d) => (
        <div className="dist-row" key={d.guesses}>
          <span className="dist-label">{d.guesses}</span>
          <div className="dist-bar" style={{ width: `${(d.count / max) * 100}%` }}>
            {d.count}
          </div>
        </div>
      ))}
    </div>
  )
}

export default function Daily() {
  const { profile, refreshProfile } = useAuth()
  const push = useToast()
  const [game, setGame] = useState(null)
  const [summary, setSummary] = useState(null)

  const loadSummary = useCallback(() => api.get('/daily/').then(setSummary).catch(() => {}), [])

  useEffect(() => {
    api.post('/games/', { mode: 'daily' }).then(setGame).catch((err) => push(err.message, 'error'))
    loadSummary()
  }, [push, loadSummary])

  const onChange = (next) => {
    setGame(next)
    if (next.status !== 'active') {
      refreshProfile()
      loadSummary()
    }
  }

  if (!game) return <p className="center muted">Loading today's puzzle…</p>

  return (
    <div>
      <div className="page-head">
        <h1>Daily Puzzle</h1>
        <p className="muted">
          {new Date(`${game.daily_date}T12:00:00`).toLocaleDateString(undefined, {
            weekday: 'long',
            month: 'long',
            day: 'numeric',
          })}
          {profile?.current_streak > 0 && ` · 🔥 ${profile.current_streak}-day streak`}
        </p>
      </div>
      <GameView
        game={game}
        onChange={onChange}
        footer={
          <>
            <p className="muted">Come back tomorrow for a new word.</p>
            {summary && <Distribution summary={summary} />}
          </>
        }
      />
    </div>
  )
}
