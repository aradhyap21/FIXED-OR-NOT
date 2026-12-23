import { useEffect, useRef, useState } from 'react'
import { type Patch, type Results, type Review, type Reviews, feedback, nextTodo, toVerdict } from './data'
import { Dots, count, describe, useCols } from './Dots'

const clean = (s?: string) => (s ?? '').replace(/\\n$/, '').replaceAll('\\n', '\n') || 'nothing'

export function Check({ data, patch: p, reviews, save, stored }: { data: Results; patch: Patch; reviews: Reviews; save: (id: string, r: Review) => void; stored: boolean }) {
  const bug = data.bugs.find(b => b.id === p.bug)
  const saved = reviews[p.id]
  const [editing, setEditing] = useState(!saved)
  const [picked, setPicked] = useState<number>()
  const cols = useCols()
  const savedAt = useRef(0)
  const nextLink = useRef<HTMLAnchorElement>(null)
  const i = data.patches.indexOf(p), total = data.patches.length
  const next = nextTodo(data.patches, reviews, p.id), skip = nextTodo(data.patches, { ...reviews, [p.id]: { verdict: 'real', reason: '' } }, p.id)
  const marks = p.outcomes ?? ''
  const done = Object.keys(reviews).length

  const choose = (choice: 'fixed' | 'not') => {
    save(p.id, { verdict: toVerdict(choice, p), reason: saved?.reason ?? '' })
    savedAt.current = Date.now()
    setEditing(false)
    requestAnimationFrame(() => nextLink.current?.focus({ preventScroll: true }))
  }
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (!editing || e.ctrlKey || e.metaKey || e.altKey) return
      if (e.key === '1') choose('fixed')
      if (e.key === '2') choose('not')
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  })

  const crashStage = p.stages.find(s => s.id === 'crash'), testStage = p.stages.find(s => s.id === 'tests')
  const said = saved && feedback(p, saved.verdict)
  return <main className="check wrap">
    <div className="bar"><progress max={total} value={done} aria-label="Fixes checked" /><span>{done} of {total} done</span></div>
    <div className="play">
      <section className="tale">
        <h1>{bug?.name ?? bug?.title ?? p.bug}</h1>
        <p className="big">{bug?.does ?? bug?.summary} {bug?.broke} Then someone fixed it.</p>
        <h2>We tested the fix</h2>
        <ul className="facts">
          {!crashStage ? <Fact ok={false} what="Running it" result="It can’t run" />
            : <Fact ok={crashStage.ok} what="The thing that crashed it" result={crashStage.ok ? 'Works now' : 'Still crashes'} />}
          {testStage && <Fact ok={testStage.ok} what="Normal use" result={testStage.ok ? 'Works' : 'Goes wrong'} />}
          {marks && <Fact ok={marks.includes('x') ? false : marks.includes('d') ? null : true} what={`${marks.length} similar tries`}
            result={marks.includes('x') ? `${count(marks, 'x')} crashed` : marks.includes('d') ? `${count(marks, 'd')} different` : 'All worked'} />}
        </ul>
      </section>
      <section className="tries" aria-label="Every try">
        {marks ? <>
          <Dots marks={marks} cols={cols} label={describe(marks)} picked={picked} onPick={setPicked} />
          <ul className="key">
            {marks.includes('x') && <li className="crash">Crashed</li>}
            {marks.includes('d') && <li className="diff">Different answer</li>}
            {marks.includes('.') && <li className="same">Worked</li>}
          </ul>
          <p className="tip" aria-live="polite">{picked === undefined ? 'Tap a dot, or use the arrow keys, to see what we tried.'
            : <>We typed <code>{bug?.inputs?.[picked] || 'nothing'}</code> {marks[picked] === 'x' ? <strong className="bad">and it crashed.</strong>
              : marks[picked] === 'd' ? <>and got <code>{clean(p.outputs?.[picked])}</code>. The correct answer is <code>{clean(bug?.expected?.[picked])}</code>.</>
              : <>and got <code>{clean(bug?.expected?.[picked])}</code>. That’s correct.</>}</>}</p>
        </> : <p className="none">No dots here. The fix can’t run, so there was nothing to try.</p>}
      </section>
    </div>

    <section className="answer" aria-label="Your answer">
      {editing || !said ? <>
        <h2>So, is it fixed?</h2>
        <div className="choices">
          <button id="fixed" onClick={() => choose('fixed')}><Icon ok />Fixed</button>
          <button id="not" onClick={() => choose('not')}><Icon ok={false} />Not fixed</button>
        </div>
      </> : <div className="said">
        <div role="status"><h2>{said.title}</h2><p>{said.text}{p.note && ` ${p.note}.`}</p>
          {!stored && <p className="bad">Your browser won’t save answers, so keep this page open until you finish.</p>}</div>
        <p className="acts">
          <a ref={nextLink} className="button" href={next ? `#patch-${next.id}` : '#results'} onClick={e => { if (Date.now() - savedAt.current < 400) e.preventDefault() }}>{next ? 'Next' : 'See my results'}</a>
          <button className="link" onClick={() => setEditing(true)}>Change my answer</button>
        </p>
        <label className="why">Why? (optional)
          <input value={saved.reason} maxLength={300} onChange={e => save(p.id, { ...saved, reason: e.target.value })} /></label>
      </div>}
    </section>

    <div className="under">
      <span>{i > 0 && <a href={`#patch-${data.patches[i - 1].id}`}>Back</a>}{editing && skip && skip !== p && <a href={`#patch-${skip.id}`}>Skip</a>}</span>
      <details><summary>Show the code (for programmers)</summary>
        <p>{bug?.title}. {bug?.summary}</p>
        <div className="diffs">
          <div><h3>This fix{p.model !== 'sample' && `, by ${p.model}`}</h3>{p.diff.length ? <Diff lines={p.diff} /> : <p>No usable code.</p>}</div>
          <div><h3>The correct fix</h3><Diff lines={bug?.developer_diff ?? []} /></div>
        </div>
        <h3>Test log</h3><pre>{p.stages.map(s => `${s.ok ? 'pass' : 'FAIL'}  ${s.detail}`).join('\n')}{p.crash_report && `\n\nInput: ${p.failing_input}\n${p.crash_report}`}</pre>
        {bug && <><h3>Program before the fix</h3><pre>{bug.code}</pre></>}
      </details>
    </div>
  </main>
}

function Fact({ ok, what, result }: { ok: boolean | null; what: string; result: string }) {
  return <li className={ok === null ? 'maybe' : ok ? 'ok' : 'no'}><Icon ok={ok} /><span>{what}</span><strong>{result}</strong></li>
}

function Icon({ ok }: { ok: boolean | null }) {
  return <svg className="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="11" /><path d={ok === null ? 'M7 12h10' : ok ? 'M7 12.5l3.5 3.5L17 8.8' : 'M8 8l8 8M16 8l-8 8'} /></svg>
}

function Diff({ lines }: { lines: string[] }) {
  return <pre className="diff">{lines.map((l, i) => l.startsWith('@@') ? <span key={i} className="gap">Line {/\+(\d+)/.exec(l)?.[1]}</span>
    : <span key={i} className={l[0] === '+' ? 'add' : l[0] === '-' ? 'del' : ''}>{l || ' '}</span>)}</pre>
}
