import { Link } from 'react-router-dom'
import { useAuth } from '../lib/auth'

const MODES = [
  { to: '/daily', title: 'Daily Puzzle', text: 'One shared word a day. Keep your streak alive.' },
  { to: '/play', title: 'Solitaire', text: 'Pick a category and play as many puzzles as you like.' },
  { to: '/challenges', title: 'Challenges', text: 'Solve puzzles other players wrote, or publish your own.' },
  { to: '/multiplayer', title: 'Multiplayer', text: 'Race friends to the same hidden word in real time.' },
]

export default function Home() {
  const { profile } = useAuth()
  return (
    <div className="home">
      <section className="hero">
        <h1>
          Guess the word. <span className="accent">Beat the Yard.</span>
        </h1>
        <p className="lead">
          Find the hidden word in a few guesses. Green means right letter, right spot. Gold means it's in the
          word somewhere else. Gray means it isn't there at all.
        </p>
        <div className="demo-row" aria-hidden="true">
          {['B', 'I', 'S', 'O', 'N'].map((l, i) => (
            <div key={l} className={`tile ${['correct', 'present', 'absent', 'correct', 'present'][i]}`}>
              {l}
            </div>
          ))}
        </div>
        {!profile && (
          <Link to="/login" className="btn primary big">
            Sign in to play
          </Link>
        )}
        {profile && profile.current_streak > 0 && (
          <p className="streak">🔥 {profile.current_streak}-day streak</p>
        )}
      </section>

      <section className="mode-grid">
        {MODES.map((m) => (
          <Link key={m.to} to={m.to} className="mode-card">
            <h2>{m.title}</h2>
            <p>{m.text}</p>
          </Link>
        ))}
      </section>
    </div>
  )
}
