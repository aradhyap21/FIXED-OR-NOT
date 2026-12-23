import { type ReactNode, type Ref, useEffect, useRef, useState } from 'react'
import { ArrowRight, Check as CheckIcon, Copy, Minus, X } from 'lucide-react'

const Arrow = () => <span className="relay" aria-hidden="true"><ArrowRight /><ArrowRight /></span>

/** The main action. The square fills on hover and one arrow hands over to the next. */
export function Main({ href, onClick, disabled, children, type = 'button', ref }: { href?: string; onClick?: () => void; disabled?: boolean; children: ReactNode; type?: 'button' | 'submit'; ref?: Ref<HTMLAnchorElement> }) {
  return href ? <a ref={ref} className="main" href={href} onClick={e => { if (disabled) e.preventDefault(); else onClick?.() }}><span>{children}</span><Arrow /></a>
    : <button className="main" type={type} onClick={onClick} disabled={disabled}><span>{children}</span><Arrow /></button>
}

/** A button that turns into its own receipt. */
export function Sent({ icon, done, children, sent, onClick, disabled, main }: { icon: ReactNode; done: boolean; children: string; sent: string; onClick: () => void; disabled?: boolean; main?: boolean }) {
  return <button type="button" className={`sent ${main ? 'main' : 'side'}${done ? ' is-done' : ''}`} onClick={onClick} disabled={disabled || done}>
    <span className="swap" aria-hidden="true"><i>{icon}</i><i><CheckIcon /></i></span><span aria-live="polite">{done ? sent : children}</span></button>
}

export function CopyButton({ text, children = 'Copy the fix', main }: { text: string; children?: string; main?: boolean }) {
  const [state, set] = useState<'' | 'done' | 'blocked'>('')
  useEffect(() => { if (state !== 'done') return; const t = setTimeout(() => set(''), 2500); return () => clearTimeout(t) }, [state])
  return <><Sent icon={<Copy />} done={state === 'done'} sent="Copied" main={main} onClick={() => { (navigator.clipboard?.writeText(text) ?? Promise.reject()).then(() => set('done'), () => set('blocked')) }}>{children}</Sent>
    {state === 'blocked' && <textarea readOnly rows={8} value={text} aria-label="Copy this by hand" onFocus={e => e.target.select()} />}</>
}

/** Letters roll to a second copy of themselves. Screen readers get the word once. */
export const Roll = ({ children }: { children: string }) => <><span className="roll" aria-hidden="true">{[...children].map((c, i) => <span key={i} data-c={c} style={{ transitionDelay: `${i * 18}ms` }}>{c}</span>)}</span><span className="sr">{children}</span></>

export type Tone = 'good' | 'ask' | 'bad' | 'plain'
export function Mark({ tone }: { tone: Tone }) {
  return <span className={`mark ${tone}`} aria-hidden="true">{tone === 'good' ? <CheckIcon /> : tone === 'bad' ? <X /> : <Minus />}</span>
}

/** A line that draws itself around a card. */
export const Trace = () => <svg className="trace" aria-hidden="true"><rect x="1" y="1" width="100%" height="100%" rx="13" pathLength="100" /></svg>

/** Tilts a little towards the pointer. */
export function Tilt({ href, children, className = '' }: { href: string; children: ReactNode; className?: string }) {
  const el = useRef<HTMLAnchorElement>(null)
  const set = (x: number, y: number) => { el.current?.style.setProperty('--x', `${x}deg`); el.current?.style.setProperty('--y', `${y}deg`) }
  return <a ref={el} className={`card tilt ${className}`} href={href} onPointerMove={e => {
    if (e.pointerType !== 'mouse') return
    const b = e.currentTarget.getBoundingClientRect()
    set(((e.clientX - b.left) / b.width - .5) * 5, (.5 - (e.clientY - b.top) / b.height) * 5)
  }} onPointerLeave={() => set(0, 0)}><Trace />{children}</a>
}

export function Diff({ lines }: { lines: string[] }) {
  return <pre className="diff" tabIndex={0} aria-label="What changed">{lines.map((l, i) => l.startsWith('@@') ? <span key={i} className="gap">Line {/\+(\d+)/.exec(l)?.[1]}</span>
    : <span key={i} className={l[0] === '+' ? 'add' : l[0] === '-' ? 'del' : ''}>{l || ' '}</span>)}</pre>
}

export function Page({ title, text, children, tone, wide = true, className = '' }: { title: string; text?: ReactNode; children?: ReactNode; tone?: string; wide?: boolean; className?: string }) {
  return <main className={`wrap page ${className}`} id="main" tabIndex={-1}><div className={wide ? '' : 'narrow'}>
    <h1 className={tone}>{title}</h1>{text && <p className="lead">{text}</p>}{children}</div></main>
}
