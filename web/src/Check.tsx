import { useEffect, useRef, useState } from 'react'
import { type Patch, type Results, type Review, type Reviews, feedback, nextTodo, toVerdict } from './data'
import { Dots, Key, count, describe } from './Dots'
import { Diff, Main, Mark } from './ui'
import { ArrowLeft, Check as Yes, X } from 'lucide-react'

const clean = (s?: string) => (s ?? '').replace(/\\n$/, '').replaceAll('\\n', '\n') || 'nothing'

export function Check({ data, patch: p, reviews, save, stored }: { data: Results; patch: Patch; reviews: Reviews; save: (id: string, r: Review) => void; stored: boolean }) {
  const bug = data.bugs.find(b => b.id === p.bug)
  const saved = reviews[p.id]
  const [editing, setEditing] = useState(!saved)
  const [picked, setPicked] = useState<number>()
  const [early, setEarly] = useState(false)  // so a double click on an answer can't skip the explanation
  const nextLink = useRef<HTMLAnchorElement>(null)
  const i = data.patches.indexOf(p), total = data.patches.length
  const next = nextTodo(data.patches, reviews, p.id), skip = nextTodo(data.patches, { ...reviews, [p.id]: { verdict: 'real', reason: '' } }, p.id)
  const marks = p.outcomes ?? ''
  const done = Object.keys(reviews).length

  const choose = (choice: 'fixed' | 'not') => {
    save(p.id, { verdict: toVerdict(choice, p), reason: saved?.reason ?? '' })
    setEarly(true); setTimeout(() => setEarly(false), 400)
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
  return <main className="check wrap page" id="main" tabIndex={-1}>
    <div className="bar"><progress max={total} value={done} aria-label="Fixes checked" /><span>{done} of {total} done</span></div>
    <div className="play">
      <section className="tale">
        <h1>{bug?.name ?? bug?.title ?? p.bug}</h1>
        <p className="lead">{bug?.does ?? bug?.summary} {bug?.broke} Then someone fixed it.</p>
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
          <Dots marks={marks} label={describe(marks)} picked={picked} onPick={setPicked} />
          <Key marks={marks} />
          <p className="tip" aria-live="polite">{picked === undefined ? 'Tap a dot, or use the arrow keys, to see what we tried.'
            : <>We typed <code>{bug?.inputs?.[picked] || 'nothing'}</code> {marks[picked] === 'x' ? <b>and it crashed.</b>
              : marks[picked] === 'd' ? <>and got <code>{clean(p.outputs?.[picked])}</code>. The correct answer is <code>{clean(bug?.expected?.[picked])}</code>.</>
              : <>and got <code>{clean(bug?.expected?.[picked])}</code>. That’s correct.</>}</>}</p>
        </> : <p className="none">No dots here. The fix can’t run, so there was nothing to try.</p>}
      </section>
    </div>

    <section className="answer" aria-label="Your answer">
      {editing || !said ? <>
        <h2>So, is it fixed?</h2>
        <div className="choices">
          <button id="fixed" onClick={() => choose('fixed')}><Yes />Fixed</button>
          <button id="not" onClick={() => choose('not')}><X />Not fixed</button>
        </div>
      </> : <div className="said">
        <div role="status"><h2>{said.title}</h2><p>{said.text}{p.note && ` ${p.note}.`}</p>
          {!stored && <p className="bad">Your browser won’t save answers, so keep this page open until you finish.</p>}</div>
        <p className="acts">
          <Main ref={nextLink} href={next ? `#patch-${next.id}` : '#results'} disabled={early}>{next ? 'Next' : 'My results'}</Main>
          <button className="side" type="button" onClick={() => setEditing(true)}>Change answer</button>
        </p>
        <label className="why">Why? (optional)
          <input value={saved.reason} maxLength={300} onChange={e => save(p.id, { ...saved, reason: e.target.value })} /></label>
      </div>}
    </section>

    <div className="under">
      <span>{i > 0 && <a className="side" href={`#patch-${data.patches[i - 1].id}`}><ArrowLeft />Back</a>}{editing && skip && skip !== p && <a className="side" href={`#patch-${skip.id}`}>Skip</a>}</span>
      <details><summary>See the code</summary>
        <p>{bug?.title}. {bug?.summary}</p>
        <div className="diffs">
          <div><h3>This fix{p.model !== 'sample' && `, by ${p.model}`}</h3>{p.diff.length ? <Diff lines={p.diff} /> : <p>No usable code.</p>}</div>
          <div><h3>The correct fix</h3><Diff lines={bug?.developer_diff ?? []} /></div>
        </div>
        <h3>Test log</h3><pre tabIndex={0}>{p.stages.map(s => `${s.ok ? 'pass' : 'FAIL'}  ${s.detail}`).join('\n')}{p.crash_report && `\n\nInput: ${p.failing_input}\n${p.crash_report}`}</pre>
        {bug && <><h3>Program before the fix</h3><pre tabIndex={0}>{bug.code}</pre></>}
      </details>
    </div>
  </main>
}

function Fact({ ok, what, result }: { ok: boolean | null; what: string; result: string }) {
  return <li className={ok === null ? 'maybe' : ok ? 'ok' : 'no'}><Mark tone={ok === null ? 'ask' : ok ? 'good' : 'bad'} /><span>{what}</span><strong>{result}</strong></li>
}
