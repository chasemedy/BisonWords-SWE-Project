import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Board from '../components/Board'
import GameView from '../components/GameView'
import { useToast } from '../components/Toast'
import { api, currentToken, socketUrl } from '../lib/api'
import { useAuth } from '../lib/auth'

function formatTime(ms) {
  if (ms == null) return ''
  return `${(ms / 1000).toFixed(1)}s`
}

function Standings({ room, meId }) {
  return (
    <ol className="standings">
      {room.players.map((p) => (
        <li key={p.user_id} className={`${p.user_id === meId ? 'me' : ''} ${p.solved ? 'solved' : ''}`}>
          <div className="st-head">
            <span className="place">{p.place}</span>
            <span className="name">
              {p.display_name}
              {p.user_id === room.host_id && <span className="chip tiny">host</span>}
            </span>
            <span className="st-info">
              {p.solved && `Solved in ${p.guesses_used} · ${formatTime(p.time_ms)}`}
              {!p.solved && p.finished && 'Out of guesses'}
              {!p.finished && room.status === 'playing' && `${p.guesses_used}/${room.max_guesses}`}
              {p.score != null && ` · +${p.score}`}
            </span>
          </div>
          {room.status !== 'waiting' && p.user_id !== meId && (
            <Board
              small
              wordLength={room.word_length}
              maxGuesses={room.max_guesses}
              guesses={p.marks.map((marks) => ({ marks }))}
              active={false}
            />
          )}
        </li>
      ))}
    </ol>
  )
}

export default function MatchRoom() {
  const { code } = useParams()
  const { profile, refreshProfile } = useAuth()
  const push = useToast()
  const [room, setRoom] = useState(null)
  const [game, setGame] = useState(null)
  const [error, setError] = useState('')
  const [live, setLive] = useState(false)
  const lastStatus = useRef(null)

  const load = useCallback(async () => {
    try {
      let data = await api.get(`/matches/${code}/`)
      if (!data.my_game && data.status === 'waiting') data = await api.post(`/matches/${code}/join/`)
      setRoom(data)
      setGame(data.my_game)
    } catch (err) {
      setError(err.status === 404 ? 'No room with that code.' : err.message)
    }
  }, [code])

  useEffect(() => {
    load()
  }, [load])

  // Live updates over websocket; fall back to polling if the socket drops.
  useEffect(() => {
    if (!room?.my_game) return undefined
    let ws
    let closed = false
    let poll
    const startPolling = () => {
      if (!poll) poll = setInterval(() => api.get(`/matches/${code}/`).then(setRoom).catch(() => {}), 3000)
    }
    currentToken().then((token) => {
      if (closed) return
      ws = new WebSocket(socketUrl(`/ws/matches/${code}/`, token))
      ws.onopen = () => setLive(true)
      ws.onmessage = (e) => {
        const msg = JSON.parse(e.data)
        if (msg.type === 'state') setRoom((r) => ({ ...r, ...msg.state }))
      }
      ws.onclose = () => {
        setLive(false)
        if (!closed) startPolling()
      }
    })
    return () => {
      closed = true
      if (ws) ws.close()
      if (poll) clearInterval(poll)
    }
  }, [code, room?.my_game?.id]) // eslint-disable-line react-hooks/exhaustive-deps

  // React to status changes pushed by the server.
  useEffect(() => {
    if (!room) return
    if (lastStatus.current === 'waiting' && room.status === 'playing') push('Go!')
    if (room.status === 'finished' && lastStatus.current && lastStatus.current !== 'finished') {
      api.get(`/matches/${code}/`).then((d) => {
        setRoom(d)
        setGame(d.my_game)
      })
      refreshProfile()
    }
    lastStatus.current = room.status
  }, [room, code, push, refreshProfile])

  const start = async () => {
    try {
      const data = await api.post(`/matches/${code}/start/`)
      setRoom(data)
      setGame(data.my_game)
    } catch (err) {
      push(err.message, 'error')
    }
  }

  const copyLink = () => {
    navigator.clipboard?.writeText(code)
    push('Room code copied')
  }

  if (error)
    return (
      <div className="card narrow center">
        <p className="error">{error}</p>
        <Link to="/multiplayer">Back to lobby</Link>
      </div>
    )
  if (!room) return <p className="center muted">Joining room…</p>

  const isHost = profile && room.host_id === profile.id
  const me = room.players.find((p) => p.user_id === profile?.id)

  return (
    <div className="match">
      <div className="page-head split">
        <div>
          <h1>
            Room{' '}
            <button type="button" className="room-code" onClick={copyLink} title="Copy code">
              {room.code}
            </button>
          </h1>
          <p className="muted">
            {room.category_label} · {room.word_length} letters · {room.players.length} player
            {room.players.length !== 1 && 's'}
            <span className={`live ${live ? 'on' : ''}`}>{live ? '● live' : '○ polling'}</span>
          </p>
        </div>
        {room.status === 'waiting' && isHost && (
          <button type="button" className="btn primary big" onClick={start}>
            Start race
          </button>
        )}
      </div>

      {!game && <p className="card">This race started without you. Watch the standings below.</p>}

      <div className="match-grid">
        <div>
          {room.status === 'waiting' && (
            <div className="card center waiting">
              <p>Share the code <strong>{room.code}</strong> with friends.</p>
              <p className="muted">{isHost ? 'Start when everyone is in.' : 'Waiting for the host to start…'}</p>
            </div>
          )}
          {game && room.status !== 'waiting' && (
            <GameView
              game={{ ...game, locked: room.status !== 'playing' && game.status === 'active' }}
              onChange={setGame}
              allowHelp={false}
              footer={
                room.status === 'finished' ? (
                  <p className="place-text">
                    You finished #{me?.place} of {room.players.length}
                  </p>
                ) : (
                  <p className="muted">Waiting for the others to finish…</p>
                )
              }
            />
          )}
          {room.status === 'finished' && (
            <div className="row-btns center">
              <Link to="/multiplayer" className="btn primary">
                New race
              </Link>
            </div>
          )}
        </div>
        <aside>
          <h2>Standings</h2>
          <Standings room={room} meId={profile?.id} />
        </aside>
      </div>
    </div>
  )
}
