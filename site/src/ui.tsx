import { type ReactNode, useEffect, useState } from 'react'
import { Check, Copy, DoorClosed, DoorOpen } from 'lucide-react'
import type { WebFix, WebRun } from '../../web/src/api'
import { doors, openCount, says } from './words'

/** A door that swings away from you. Light comes through when it is open. */
export function Door({ open, children }: { open: boolean; children?: ReactNode }) {
  return <span className="door" data-open={open} aria-hidden="true"><span className="in"><span className="room">{children}</span><span className="leaf"><i /><i /><b /></span></span></span>
}

export function CopyButton({ text, children, main }: { text: string; children: string; main?: boolean }) {
  const [state, set] = useState<'' | 'done' | 'blocked'>('')
  useEffect(() => { if (state !== 'done') return; const t = setTimeout(() => set(''), 2500); return () => clearTimeout(t) }, [state])
  return <><button type="button" className={`btn${main ? ' main' : ''}`} onClick={() => { (navigator.clipboard?.writeText(text) ?? Promise.reject()).then(() => set('done'), () => set('blocked')) }}>
    {state === 'done' ? <Check aria-hidden="true" /> : <Copy aria-hidden="true" />}<span aria-live="polite">{state === 'done' ? 'Copied' : children}</span></button>
    {state === 'blocked' && <textarea readOnly rows={4} value={text} aria-label="Copy this by hand" onFocus={e => e.target.select()} />}</>
}

/** Buttons where exactly one is on. */
export function Switch<T extends string | number>({ label, value, set, options }: { label: string; value: T; set: (v: T) => void; options: [T, string][] }) {
  return <div className="switch" role="group" aria-label={label}>{options.map(([v, name]) => <button key={v} type="button" aria-pressed={v === value} onClick={() => set(v)}>{name}</button>)}</div>
}

export function Diff({ lines }: { lines: string[] }) {
  return <pre className="diff" tabIndex={0} aria-label="What changed">{lines.map((l, i) => l.startsWith('@@') ? <span key={i} className="gap">Line {/\+(\d+)/.exec(l)?.[1]}</span>
    : <span key={i} className={l[0] === '+' ? 'add' : l[0] === '-' ? 'del' : ''}>{l || ' '}</span>)}</pre>
}

/** Every break-in as a door, before and after a fix. The same code draws the recording and a real check. */
export function Hall({ run, fixes, start = 0 }: { run: WebRun; fixes: WebFix[]; start?: number }) {
  const [n, setN] = useState(start)
  const [id, setId] = useState('')
  const fix = fixes.find(f => f.n === n) ?? null
  const all = doors(run, fix), door = all.find(d => d.id === id) ?? all[0], open = openCount(all), missed = all.filter(d => d.state !== 'open' && d.state !== 'safe').length
  if (!door) return null
  const after = fix && door.after
  return <div className="hall">
    <div className="wall"><div className="wrap">
      <div className="bar">
        <p className="count" role="status">{open} of {all.length} doors opened{missed > 0 && `, ${missed} not tried`}</p>
        {fixes.length > 0 && <Switch label="Show the doors" value={n} set={setN} options={[[0, 'Before'], ...fixes.map(f => [f.n, fixes.length > 1 ? `After fix ${f.n}` : 'After the fix'] as [number, string])]} />}
      </div>
      <ul className="row">{all.map((d, i) => <li key={d.id} style={{ '--i': i } as React.CSSProperties}>
        <button type="button" aria-pressed={d.id === door.id} onClick={() => setId(d.id)}>
          <Door open={d.state === 'open'} /><span className="floor" data-open={d.state === 'open'} aria-hidden="true"><i /></span>
          <span className="name">{d.title.replace(/(\w)\//g, '$1/\u200b')}</span><span className={d.state === 'open' || d.state === 'safe' ? 'sr' : 'untried'}>{says(d.state)}</span>
        </button></li>)}</ul>
    </div></div>
    <div className="wrap tried">
      <div><h3>{door.title}</h3><p>What Ben tried:</p><p className="mono">{door.before.request || 'A look around'}</p></div>
      <dl>
        <Answer when={fix ? 'Before the fix' : 'What happened'} f={door.before} />
        {after && <Answer when="After the fix" f={after} />}
      </dl>
    </div>
  </div>
}

function Answer({ when, f }: { when: string; f: { state: 'open' | 'safe' | 'skipped' | 'error'; detail: string; response: string } }) {
  return <div className="answer"><dt>{when}</dt><dd><strong className={f.state}>{f.state === 'open' ? <DoorOpen aria-hidden="true" /> : <DoorClosed aria-hidden="true" />}{says(f.state)}</strong>
    <p>{f.detail}</p>{f.response && <p className="mono">{f.response}</p>}</dd></div>
}
