import { useCallback, useEffect, useState } from 'react'
import { api } from '../lib/api'
import Board from './Board'
import Keyboard from './Keyboard'
import { announceBadges, useToast } from './Toast'

const RESULT_TEXT = {
  won: 'You got it!',
  lost: 'Out of guesses.',
  revealed: 'Answer revealed.',
}

/**
 * The playable puzzle used by every mode. Owns the typing state; the parent
 * owns the game object and gets every server update through onChange.
 */
export default function GameView({ game, onChange, allowHelp = true, footer = null }) {
  const push = useToast()
  const [current, setCurrent] = useState('')
  const [busy, setBusy] = useState(false)
  const [shake, setShake] = useState(false)

  const over = game.status !== 'active'
  const locked = over || busy || game.locked

  useEffect(() => setCurrent(''), [game.id])

  const fail = useCallback(
    (message) => {
      push(message, 'error')
      setShake(true)
      setTimeout(() => setShake(false), 450)
    },
    [push],
  )

  const submit = useCallback(async () => {
    if (current.length !== game.word_length) {
      fail(`Need ${game.word_length} letters`)
      return
    }
    setBusy(true)
    try {
      const next = await api.post(`/games/${game.id}/guess/`, { word: current })
      setCurrent('')
      onChange(next)
      announceBadges(push, next.new_badges)
    } catch (err) {
      fail(err.message)
    } finally {
      setBusy(false)
    }
  }, [current, game.id, game.word_length, onChange, push, fail])

  const onKey = useCallback(
    (key) => {
      if (locked) return
      if (key === 'ENTER') submit()
      else if (key === 'BACKSPACE') setCurrent((c) => c.slice(0, -1))
      else if (/^[A-Z]$/.test(key)) setCurrent((c) => (c.length < game.word_length ? c + key : c))
    },
    [locked, submit, game.word_length],
  )

  useEffect(() => {
    const handler = (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName)) return
      const key = e.key === 'Enter' ? 'ENTER' : e.key === 'Backspace' ? 'BACKSPACE' : e.key.toUpperCase()
      if (key === 'ENTER' || key === 'BACKSPACE' || /^[A-Z]$/.test(key)) {
        e.preventDefault()
        onKey(key)
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [onKey])

  const takeHint = async () => {
    setBusy(true)
    try {
      const next = await api.post(`/games/${game.id}/hint/`)
      onChange(next)
    } catch (err) {
      push(err.message, 'error')
    } finally {
      setBusy(false)
    }
  }

  const reveal = async () => {
    if (!window.confirm('Reveal the answer? This ends the puzzle and costs points.')) return
    setBusy(true)
    try {
      const next = await api.post(`/games/${game.id}/reveal/`)
      onChange(next)
      announceBadges(push, next.new_badges)
    } catch (err) {
      push(err.message, 'error')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="game">
      <div className="game-meta">
        <span className="chip">{game.category_label}</span>
        <span className="muted">
          {game.word_length} letters · {game.guesses.length}/{game.max_guesses} guesses
        </span>
      </div>

      <Board
        wordLength={game.word_length}
        maxGuesses={game.max_guesses}
        guesses={game.guesses}
        current={current}
        active={!over}
        shake={shake}
      />

      {game.hints?.length > 0 && (
        <ul className="hints" aria-label="Hints">
          {game.hints.map((h, i) => (
            <li key={i}>
              <strong>Hint {i + 1}:</strong> {h.text}
            </li>
          ))}
        </ul>
      )}

      {over ? (
        <div className={`result result-${game.status}`} role="status">
          <h2>{RESULT_TEXT[game.status]}</h2>
          <p>
            The word was <strong className="answer">{game.word}</strong>
          </p>
          <p className="score">
            {game.score >= 0 ? '+' : ''}
            {game.score} points
          </p>
          {footer}
        </div>
      ) : (
        <>
          {allowHelp && (
            <div className="help-row">
              <button type="button" className="btn ghost" onClick={takeHint} disabled={locked || game.hints_used >= 3}>
                Hint (−20) {game.hints_used > 0 && `· ${3 - game.hints_used} left`}
              </button>
              <button type="button" className="btn ghost danger" onClick={reveal} disabled={locked}>
                Reveal answer
              </button>
            </div>
          )}
          <Keyboard letters={game.letters} onKey={onKey} disabled={locked} />
        </>
      )}
    </div>
  )
}
