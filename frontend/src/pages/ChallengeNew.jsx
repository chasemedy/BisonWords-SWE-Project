import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { announceBadges, useToast } from '../components/Toast'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useCategories } from '../lib/useCategories'

export default function ChallengeNew() {
  const categories = useCategories()
  const navigate = useNavigate()
  const push = useToast()
  const { refreshProfile } = useAuth()
  const [form, setForm] = useState({ title: '', word: '', category: 'general', max_attempts: 6 })
  const [clues, setClues] = useState(['', '', ''])
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value })
  const word = form.word.toUpperCase().replace(/[^A-Z]/g, '')
  const wordOk = word.length >= 4 && word.length <= 8

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setSaving(true)
    try {
      const created = await api.post('/challenges/', {
        ...form,
        word,
        max_attempts: Number(form.max_attempts),
        clues: clues.filter((c) => c.trim()),
      })
      announceBadges(push, created.new_badges)
      push('Challenge published')
      refreshProfile()
      navigate(`/challenges/${created.id}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="card narrow stack" onSubmit={submit}>
      <h1>Create a challenge</h1>
      <p className="muted">Pick a secret word, add up to three clues, and publish it for everyone to try.</p>

      <label htmlFor="title">Title</label>
      <input id="title" value={form.title} onChange={set('title')} maxLength={80} placeholder="Homecoming warm-up" required />

      <label htmlFor="word">Secret word (4 to 8 letters)</label>
      <input
        id="word"
        value={word}
        onChange={set('word')}
        maxLength={8}
        className="word-input"
        autoComplete="off"
        spellCheck="false"
        required
      />
      {word && !wordOk && <p className="error small">Needs 4 to 8 letters.</p>}

      <div className="two-col">
        <div className="stack">
          <label htmlFor="category">Category</label>
          <select id="category" value={form.category} onChange={set('category')}>
            {categories.map((c) => (
              <option key={c.key} value={c.key}>
                {c.label}
              </option>
            ))}
          </select>
        </div>
        <div className="stack">
          <label htmlFor="attempts">Attempts allowed</label>
          <select id="attempts" value={form.max_attempts} onChange={set('max_attempts')}>
            {[3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </div>
      </div>

      <fieldset className="stack">
        <legend>Clues (optional, shown in order when a player asks for a hint)</legend>
        {clues.map((c, i) => (
          <input
            key={i}
            value={c}
            maxLength={140}
            placeholder={`Clue ${i + 1}`}
            aria-label={`Clue ${i + 1}`}
            onChange={(e) => setClues(clues.map((x, j) => (j === i ? e.target.value : x)))}
          />
        ))}
      </fieldset>

      {error && <p className="error">{error}</p>}
      <button className="btn primary full" disabled={saving || !wordOk || !form.title.trim()}>
        {saving ? 'Publishing…' : 'Publish challenge'}
      </button>
    </form>
  )
}
