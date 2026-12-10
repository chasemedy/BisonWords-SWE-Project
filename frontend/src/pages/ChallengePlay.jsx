import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import GameView from '../components/GameView'
import { useToast } from '../components/Toast'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'

const STATUS_LABEL = { won: 'Solved', lost: 'Missed', revealed: 'Revealed' }

function formatTime(ms) {
  if (ms == null) return '—'
  const s = Math.round(ms / 1000)
  return s < 60 ? `${s}s` : `${Math.floor(s / 60)}m ${s % 60}s`
}

function ChallengeBoard({ attempts }) {
  if (!attempts.length) return <p className="muted">No finished attempts yet.</p>
  return (
    <table className="table">
      <thead>
        <tr>
          <th>#</th>
          <th>Player</th>
          <th>Result</th>
          <th>Guesses</th>
          <th>Hints</th>
          <th>Time</th>
          <th>Points</th>
        </tr>
      </thead>
      <tbody>
        {attempts.map((a) => (
          <tr key={a.user_id}>
            <td>{a.rank}</td>
            <td>{a.display_name}</td>
            <td>{STATUS_LABEL[a.status]}</td>
            <td>{a.guesses_used}</td>
            <td>{a.hints_used}</td>
            <td>{formatTime(a.time_ms)}</td>
            <td>{a.score}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export default function ChallengePlay() {
  const { id } = useParams()
  const navigate = useNavigate()
  const push = useToast()
  const { refreshProfile } = useAuth()
  const [board, setBoard] = useState(null)
  const [game, setGame] = useState(null)
  const [error, setError] = useState('')

  const loadBoard = useCallback(
    () =>
      api
        .get(`/challenges/${id}/leaderboard/`)
        .then(setBoard)
        .catch((err) => setError(err.message)),
    [id],
  )

  useEffect(() => {
    loadBoard()
  }, [loadBoard])

  useEffect(() => {
    if (board?.challenge.my_game_id && !game) {
      api.get(`/games/${board.challenge.my_game_id}/`).then(setGame)
    }
  }, [board, game])

  const play = async () => {
    try {
      setGame(await api.post(`/challenges/${id}/play/`))
    } catch (err) {
      push(err.message, 'error')
    }
  }

  const remove = async () => {
    if (!window.confirm('Delete this challenge and all attempts?')) return
    await api.del(`/challenges/${id}/`)
    navigate('/challenges')
  }

  const onChange = (next) => {
    setGame(next)
    if (next.status !== 'active') {
      refreshProfile()
      loadBoard()
    }
  }

  if (error) return <p className="error center">{error}</p>
  if (!board) return <p className="center muted">Loading…</p>
  const c = board.challenge

  return (
    <div>
      <Link to="/challenges" className="back">
        ← All challenges
      </Link>
      <div className="page-head">
        <h1>{c.title}</h1>
        <p className="muted">
          {c.category_label} · by {c.creator} · {c.max_attempts} attempts · {c.solves}/{c.plays} solved
        </p>
      </div>

      {c.is_creator ? (
        <div className="card">
          <p>
            You made this one. Secret word: <strong className="answer">{c.word}</strong>
          </p>
          {c.clues?.length > 0 && (
            <ol className="hints">
              {c.clues.map((cl, i) => (
                <li key={i}>{cl}</li>
              ))}
            </ol>
          )}
          <button type="button" className="btn ghost danger" onClick={remove}>
            Delete challenge
          </button>
        </div>
      ) : game ? (
        <GameView game={game} onChange={onChange} />
      ) : (
        <div className="card center">
          <p>
            {c.word_length} letters. {c.clue_count > 0 ? `${c.clue_count} creator clue(s) available as hints.` : ''}
          </p>
          <button type="button" className="btn primary big" onClick={play}>
            Start challenge
          </button>
          <p className="fine">You get one attempt. Your result goes on this challenge's leaderboard.</p>
        </div>
      )}

      <section className="section">
        <h2>Leaderboard</h2>
        <ChallengeBoard attempts={board.attempts} />
      </section>
    </div>
  )
}
