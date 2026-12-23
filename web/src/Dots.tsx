/** Every dot is one try. The same place is always the same try, so fixes can be compared by eye. */
export const COLS = 26

export const count = (marks: string, m: string) => marks.split(m).length - 1

export const describe = (marks: string) => `${marks.length} tries: ${count(marks, 'x')} crashed, ${count(marks, 'd')} gave a different answer, ${count(marks, '.')} worked`

const at = (i: number) => [(i % COLS) * 20 + 10, Math.floor(i / COLS) * 20 + 10]
const HEIGHT = 11 * 20  // every picture has the same shape, however many tries it holds

export function Dots({ marks, label, picked, onPick }: { marks: string; label: string; picked?: number; onPick?: (i: number) => void }) {
  const path = (mark: string) => [...marks].map((m, i) => m === mark ? `M${at(i).join(' ')}h0` : '').join('')
  const pick = (e: React.MouseEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect()
    const col = Math.floor((e.clientX - box.left) / box.width * COLS), row = Math.floor((e.clientY - box.top) / box.height * HEIGHT / 20)
    const i = row * COLS + col
    if (i >= 0 && i < marks.length) onPick?.(i)
  }
  const move = (e: React.KeyboardEvent) => {
    const now = picked ?? -1, last = marks.length - 1
    const to = { ArrowRight: now + 1, ArrowLeft: now - 1, ArrowDown: now + COLS, ArrowUp: now - COLS, Home: 0, End: last }[e.key]
    if (to === undefined || e.ctrlKey || e.metaKey || e.altKey) return
    e.preventDefault()
    onPick?.(picked === undefined && e.key !== 'End' ? 0 : Math.min(last, Math.max(0, to)))
  }
  const keys = onPick && { role: 'slider', tabIndex: 0, onKeyDown: move, 'aria-valuemin': 1, 'aria-valuemax': marks.length, 'aria-valuenow': (picked ?? 0) + 1, 'aria-valuetext': picked === undefined ? 'No try selected' : `Try ${picked + 1}` }
  return <svg className={`dots${onPick ? ' live' : ''}`} viewBox={`0 0 ${COLS * 20} ${HEIGHT}`} role={label ? 'img' : undefined} aria-hidden={!label} aria-label={label || undefined} onClick={onPick && pick} {...keys}>
    <path className="same" d={path('.')} /><path className="diff-dot" d={path('d')} /><path className="hole" d={path('d')} /><path className="crash" d={path('x')} />
    {picked !== undefined && <circle className="picked" cx={at(picked)[0]} cy={at(picked)[1]} r="12" />}
  </svg>
}

export const Key = ({ marks }: { marks: string }) => <ul className="key">
  {marks.includes('.') && <li className="same">Worked</li>}{marks.includes('d') && <li className="diff-dot">Different answer</li>}{marks.includes('x') && <li className="crash">Crashed</li>}</ul>
