import { useState } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../lib/auth'

export default function Login() {
  const { profile, signIn, firebaseEnabled } = useAuth()
  const location = useLocation()
  const [name, setName] = useState('')
  const [error, setError] = useState('')

  if (profile) return <Navigate to={location.state?.from || '/'} replace />

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await signIn(name)
    } catch (err) {
      setError(err.message || 'Sign-in failed.')
    }
  }

  return (
    <div className="card narrow">
      <h1>Sign in</h1>
      <p className="muted">Sign in to save your scores, keep streaks, and show up on the leaderboard.</p>
      {firebaseEnabled ? (
        <button type="button" className="btn primary big full" onClick={submit}>
          Continue with Google
        </button>
      ) : (
        <form onSubmit={submit} className="stack">
          <label htmlFor="devname">Display name</label>
          <input
            id="devname"
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={40}
            placeholder="e.g. Chase"
            autoFocus
          />
          <button className="btn primary full" disabled={!name.trim()}>
            Play
          </button>
          <p className="fine">Dev sign-in: Firebase isn't configured, so any name works locally.</p>
        </form>
      )}
      {error && <p className="error">{error}</p>}
    </div>
  )
}
