import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useToast } from '../components/Toast'
import { api } from '../lib/api'
import { useCategories } from '../lib/useCategories'

export default function Multiplayer() {
  const categories = useCategories()
  const navigate = useNavigate()
  const push = useToast()
  const [category, setCategory] = useState('general')
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)

  const create = async () => {
    setBusy(true)
    try {
      const room = await api.post('/matches/', { category })
      navigate(`/multiplayer/${room.code}`)
    } catch (err) {
      push(err.message, 'error')
      setBusy(false)
    }
  }

  const join = async (e) => {
    e.preventDefault()
    const clean = code.trim().toUpperCase()
    if (!clean) return
    setBusy(true)
    try {
      await api.post(`/matches/${clean}/join/`)
      navigate(`/multiplayer/${clean}`)
    } catch (err) {
      push(err.status === 404 ? 'No room with that code.' : err.message, 'error')
      setBusy(false)
    }
  }

  return (
    <div className="mp-lobby">
      <div className="page-head">
        <h1>Multiplayer</h1>
        <p className="muted">
          Everyone gets the same word. Fewest guesses wins; ties go to the fastest. No hints in a race.
        </p>
      </div>
      <div className="two-col">
        <div className="card stack">
          <h2>Host a race</h2>
          <label htmlFor="mpcat">Category</label>
          <select id="mpcat" value={category} onChange={(e) => setCategory(e.target.value)}>
            {categories.map((c) => (
              <option key={c.key} value={c.key}>
                {c.label}
              </option>
            ))}
          </select>
          <button type="button" className="btn primary full" onClick={create} disabled={busy}>
            Create room
          </button>
        </div>
        <form className="card stack" onSubmit={join}>
          <h2>Join a race</h2>
          <label htmlFor="code">Room code</label>
          <input
            id="code"
            value={code}
            onChange={(e) => setCode(e.target.value.toUpperCase())}
            maxLength={8}
            className="word-input"
            placeholder="ABCDE"
            autoComplete="off"
          />
          <button className="btn full" disabled={busy || !code.trim()}>
            Join
          </button>
        </form>
      </div>
    </div>
  )
}
