import { useEffect, useState } from 'react'

/** Every dot is one try. The same place is always the same try, so fixes can be compared by eye. */

/** Dots per row, so the whole grid fits beside or above the answer buttons. */
export function useCols() {
  const fit = () => innerWidth <= 480 ? 22 : innerWidth <= 720 ? 32 : 18
  const [cols, set] = useState(fit)
  useEffect(() => {
    const go = () => set(fit())
    addEventListener('resize', go)
    return () => removeEventListener('resize', go)
  }, [])
  return cols
}

export const count = (marks: string, m: string) => marks.split(m).length - 1

export const describe = (marks: string) => `${marks.length} tries: ${count(marks, 'x')} crashed, ${count(marks, 'd')} gave a wrong answer, ${count(marks, '.')} worked`

const at = (i: number, cols: number) => [(i % cols) * 20 + 10, Math.floor(i / cols) * 20 + 10]

export function Dots({ marks, cols, label, picked, onPick }: { marks: string; cols: number; label: string; picked?: number; onPick?: (i: number) => void }) {
  const path = (mark: string) => [...marks].map((m, i) => m === mark ? `M${at(i, cols).join(' ')}h0` : '').join('')
  const rows = Math.ceil(marks.length / cols)
  const pick = (e: React.MouseEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect()
    const col = Math.floor((e.clientX - box.left) / box.width * cols), row = Math.floor((e.clientY - box.top) / box.height * rows)
    const i = row * cols + col
    if (i >= 0 && i < marks.length) onPick?.(i)
  }
  const move = (e: React.KeyboardEvent) => {
    const now = picked ?? -1, last = marks.length - 1
    const to = { ArrowRight: now + 1, ArrowLeft: now - 1, ArrowDown: now + cols, ArrowUp: now - cols, Home: 0, End: last }[e.key]
    if (to === undefined || e.ctrlKey || e.metaKey || e.altKey) return
    e.preventDefault()
    onPick?.(picked === undefined && e.key !== 'End' ? 0 : Math.min(last, Math.max(0, to)))
  }
  const keys = onPick && { role: 'slider', tabIndex: 0, onKeyDown: move, 'aria-valuemin': 1, 'aria-valuemax': marks.length, 'aria-valuenow': (picked ?? 0) + 1, 'aria-valuetext': picked === undefined ? 'No try selected' : `Try ${picked + 1}` }
  return <svg className={`dots${onPick ? ' live' : ''}`} viewBox={`0 0 ${cols * 20} ${rows * 20}`} role={label ? 'img' : undefined} aria-hidden={!label} aria-label={label || undefined} onClick={onPick && pick} {...keys}>
    <path className="same" d={path('.')} /><path className="diff" d={path('d')} /><path className="hole" d={path('d')} /><path className="crash" d={path('x')} />
    {picked !== undefined && <circle className="picked" cx={at(picked, cols)[0]} cy={at(picked, cols)[1]} r="12" />}
  </svg>
}
