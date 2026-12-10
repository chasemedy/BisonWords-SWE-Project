import { useEffect, useState } from 'react'
import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { useAuth } from './lib/auth'
import Home from './pages/Home'
import Login from './pages/Login'
import Solitaire from './pages/Solitaire'
import Daily from './pages/Daily'
import Challenges from './pages/Challenges'
import ChallengeNew from './pages/ChallengeNew'
import ChallengePlay from './pages/ChallengePlay'
import Multiplayer from './pages/Multiplayer'
import MatchRoom from './pages/MatchRoom'
import Leaderboard from './pages/Leaderboard'
import Profile from './pages/Profile'

function RequireAuth({ children }) {
  const { profile, ready } = useAuth()
  const location = useLocation()
  if (!ready) return <p className="center muted">Loading…</p>
  if (!profile) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return children
}

function Nav() {
  const { profile, signOut } = useAuth()
  const [open, setOpen] = useState(false)
  const location = useLocation()
  useEffect(() => setOpen(false), [location.pathname])

  const links = [
    ['/daily', 'Daily'],
    ['/play', 'Solitaire'],
    ['/challenges', 'Challenges'],
    ['/multiplayer', 'Multiplayer'],
    ['/leaderboard', 'Leaderboard'],
  ]
  return (
    <header className="nav">
      <NavLink to="/" className="brand" aria-label="BisonWords home">
        <span className="brand-b">B</span>
        <span className="brand-w">W</span>
        <span className="brand-text">BisonWords</span>
      </NavLink>
      <button type="button" className="menu-btn" aria-expanded={open} aria-label="Menu" onClick={() => setOpen(!open)}>
        ☰
      </button>
      <nav className={open ? 'open' : ''}>
        {links.map(([to, label]) => (
          <NavLink key={to} to={to}>
            {label}
          </NavLink>
        ))}
        {profile ? (
          <>
            <NavLink to="/profile" className="me-link">
              {profile.display_name} · {profile.total_points} pts
            </NavLink>
            <button type="button" className="link-btn" onClick={signOut}>
              Sign out
            </button>
          </>
        ) : (
          <NavLink to="/login">Sign in</NavLink>
        )}
      </nav>
    </header>
  )
}

export default function App() {
  const guard = (el) => <RequireAuth>{el}</RequireAuth>
  return (
    <>
      <Nav />
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/daily" element={guard(<Daily />)} />
          <Route path="/play" element={guard(<Solitaire />)} />
          <Route path="/challenges" element={guard(<Challenges />)} />
          <Route path="/challenges/new" element={guard(<ChallengeNew />)} />
          <Route path="/challenges/:id" element={guard(<ChallengePlay />)} />
          <Route path="/multiplayer" element={guard(<Multiplayer />)} />
          <Route path="/multiplayer/:code" element={guard(<MatchRoom />)} />
          <Route path="/leaderboard" element={<Leaderboard />} />
          <Route path="/profile" element={guard(<Profile />)} />
          <Route path="*" element={<p className="center">Page not found.</p>} />
        </Routes>
      </main>
    </>
  )
}
