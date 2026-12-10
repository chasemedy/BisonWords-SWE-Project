import { useState } from 'react'
import GameView from '../components/GameView'
import { useToast } from '../components/Toast'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useCategories } from '../lib/useCategories'

export default function Solitaire() {
  const categories = useCategories()
  const { refreshProfile } = useAuth()
  const push = useToast()
  const [category, setCategory] = useState('general')
  const [game, setGame] = useState(null)
  const [loading, setLoading] = useState(false)

  const start = async (cat = category) => {
    setLoading(true)
    try {
      setGame(await api.post('/games/', { mode: 'solitaire', category: cat }))
    } catch (err) {
      push(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  const onChange = (next) => {
    setGame(next)
    if (next.status !== 'active') refreshProfile()
  }

  if (!game) {
    return (
      <div className="card narrow">
        <h1>Solitaire</h1>
        <p className="muted">Pick a category. You get six guesses per puzzle.</p>
        <div className="category-grid" role="radiogroup" aria-label="Category">
          {categories.map((c) => (
            <button
              type="button"
              key={c.key}
              role="radio"
              aria-checked={category === c.key}
              className={`cat ${category === c.key ? 'selected' : ''}`}
              onClick={() => setCategory(c.key)}
            >
              {c.label}
            </button>
          ))}
        </div>
        <button type="button" className="btn primary full" onClick={() => start()} disabled={loading}>
          {loading ? 'Starting…' : 'Start puzzle'}
        </button>
      </div>
    )
  }

  return (
    <GameView
      game={game}
      onChange={onChange}
      footer={
        <div className="row-btns">
          <button type="button" className="btn primary" onClick={() => start(game.category)}>
            Next puzzle
          </button>
          <button type="button" className="btn ghost" onClick={() => setGame(null)}>
            Change category
          </button>
        </div>
      }
    />
  )
}
