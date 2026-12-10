const ROWS = ['QWERTYUIOP', 'ASDFGHJKL', 'ZXCVBNM']

export default function Keyboard({ letters = {}, onKey, disabled }) {
  return (
    <div className="keyboard" aria-label="On-screen keyboard">
      {ROWS.map((row, i) => (
        <div className="kb-row" key={row}>
          {i === 2 && (
            <button type="button" className="key wide" onClick={() => onKey('ENTER')} disabled={disabled}>
              Enter
            </button>
          )}
          {row.split('').map((k) => (
            <button
              type="button"
              key={k}
              className={`key ${letters[k] || ''}`}
              onClick={() => onKey(k)}
              disabled={disabled}
              aria-label={`${k}${letters[k] ? `, ${letters[k]}` : ''}`}
            >
              {k}
            </button>
          ))}
          {i === 2 && (
            <button type="button" className="key wide" onClick={() => onKey('BACKSPACE')} disabled={disabled} aria-label="Delete">
              ⌫
            </button>
          )}
        </div>
      ))}
    </div>
  )
}
