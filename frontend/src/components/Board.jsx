const MARK_LABEL = { correct: 'correct spot', present: 'in the word, wrong spot', absent: 'not in the word' }

function Tile({ letter, mark, pop }) {
  const label = letter ? `${letter}${mark ? `, ${MARK_LABEL[mark]}` : ''}` : 'empty'
  return (
    <div className={`tile ${mark || (letter ? 'filled' : '')} ${pop ? 'pop' : ''}`} aria-label={label}>
      {letter}
    </div>
  )
}

/**
 * Draws the grid. `guesses` are finished rows ({word, marks}), `current` is
 * the row being typed. Rows passed with marks but no word show colors only
 * (used for opponents in multiplayer).
 */
export default function Board({ wordLength, maxGuesses, guesses = [], current = '', active = true, shake = false, small = false }) {
  const rows = []
  for (let r = 0; r < maxGuesses; r++) {
    const done = guesses[r]
    let cells
    if (done) {
      cells = Array.from({ length: wordLength }, (_, i) => (
        <Tile key={i} letter={done.word ? done.word[i] : ''} mark={done.marks[i]} />
      ))
    } else if (r === guesses.length && active) {
      cells = Array.from({ length: wordLength }, (_, i) => (
        <Tile key={i} letter={current[i] || ''} pop={i === current.length - 1} />
      ))
    } else {
      cells = Array.from({ length: wordLength }, (_, i) => <Tile key={i} letter="" />)
    }
    const isCurrent = r === guesses.length && active
    rows.push(
      <div key={r} className={`row ${isCurrent && shake ? 'shake' : ''}`} role="row" aria-label={`Guess ${r + 1}`}>
        {cells}
      </div>,
    )
  }
  return (
    <div className={`board ${small ? 'board-small' : ''}`} style={{ '--cols': wordLength }} role="grid">
      {rows}
    </div>
  )
}
