import { useEffect, useState } from 'react'
import { FileCheck, RotateCcw, Square, Undo2 } from 'lucide-react'
import { ApiError, DEMOS, type DemoName, type Fix, LOCAL, type Run, api, words } from './api'
import { reuse } from './Form'
import { Dots, Key, describe } from './Dots'
import { changedLine, from, label, ranked, replay, said, story, tryStory } from './run'
import { CopyButton, Diff, Main, Mark, Page, Sent, Trace } from './ui'

export function Demo({ name }: { name: DemoName }) {
  const real = DEMOS[name], end = real.fixes.length + 1
  const [step, setStep] = useState(() => matchMedia('(prefers-reduced-motion:reduce)').matches ? end : -1)
  const [applied, setApplied] = useState<Run['applied']>(null)
  useEffect(() => { if (step < end) { const t = setTimeout(() => setStep(step + 1), 800); return () => clearTimeout(t) } }, [step, end])
  return <View run={{ ...replay(real, step), applied }} note="A recording of a real test. No real file is changed here."
    stop={() => setStep(end)} apply={async fix => setApplied({ fix, by: 'you', at: '', undone: false })} undo={async () => setApplied(a => a && { ...a, undone: true })} again={() => { setApplied(null); setStep(-1) }} />
}

export function Live({ id }: { id: string }) {
  const [run, setRun] = useState<Run>()
  const [problem, setProblem] = useState('')
  useEffect(() => {
    let on = true, t = 0
    const look = async () => {
      try {
        const r = await api.run(id)
        if (!on) return
        setRun(r); setProblem('')
        if (r.state === 'working') t = window.setTimeout(look, 600)
      } catch (e) {
        if (!on) return
        setProblem(words(e))
        if (!(e instanceof ApiError) || e.status === 0) t = window.setTimeout(look, 3000)
      }
    }
    void look()
    return () => { on = false; clearTimeout(t) }
  }, [id])
  if (!run) return problem ? <Page title="Can’t open it" text={problem}><div className="acts"><Main href="#history">See your tests</Main></div></Page> : <Page title="Opening"><div className="shimmer block" /></Page>
  const act = (f: () => Promise<Run>) => async () => { try { setRun(await f()); setProblem('') } catch (e) { setProblem(words(e)) } }
  return <View run={run} problem={problem} stop={act(() => api.stop(id))} apply={n => act(() => api.apply(id, n))()} undo={act(() => api.undo(id))} />
}

type Acts = { stop: () => void; apply: (n: number) => Promise<void>; undo: () => Promise<void>; again?: () => void }

function View({ run, note, problem, stop, apply, undo, again }: { run: Run; note?: string; problem?: string } & Acts) {
  const { title, text, tone } = story(run), d = run.decision
  const [choice, setChoice] = useState<number>()
  const [busy, setBusy] = useState(false)
  const inFile = run.applied && !run.applied.undone
  const target = d?.why === 'disagree' ? choice : d?.pick ?? undefined
  const chosen = run.fixes.find(f => f.n === target)
  const wait = async (f: () => Promise<void>) => { setBusy(true); try { await f() } finally { setBusy(false) } }
  const askable = !run.practice && LOCAL
  return <Page title={title} text={text} tone={tone} className="run">
    {note && <p className="notice">{note}</p>}
    {problem && <p className="problem" role="alert">{problem}</p>}
    {run.error && run.state === 'done' && <p className="problem">{run.error.text}</p>}
    <p className="sr" role="status">{run.state === 'working' ? 'Testing' : `${title}. ${text}`}</p>

    {d?.why === 'disagree' && d.split && !inFile && <div className="choices" role="radiogroup" aria-label={`What should it say for ${d.split.typed}?`}>
      {d.split.answers.map(a => {
        const f = run.fixes.find(x => x.n === a.fix)!
        return <label key={a.fix} className="card choice"><input type="radio" name="answer" checked={choice === a.fix} onChange={() => setChoice(a.fix)} /><Brackets />
          <strong className="mono">{said(a.says)}</strong><span className="mono">{changedLine(f)}</span><small>Fix {a.fix}</small></label>
      })}</div>}

    <div className="acts">
      {run.state === 'working' && <button className="side" type="button" onClick={stop}><Square />{note ? 'Skip to the end' : 'Stop'}</button>}
      {run.state === 'done' && !inFile && d && d.kind !== 'none' && <>
        {run.file ? <Sent main icon={<FileCheck />} done={false} sent="In your file" disabled={!chosen || busy} onClick={() => void wait(() => apply(target!))}>{d.why === 'disagree' ? 'Use this answer' : `Put it in ${run.file}`}</Sent>
          : chosen && <CopyButton main text={chosen.code!} />}
        {run.file && chosen && <CopyButton text={chosen.code!} />}</>}
      {inFile && <><Sent icon={<FileCheck />} done sent="In your file" onClick={() => {}}>In your file</Sent><button className="side" type="button" disabled={busy} onClick={() => void wait(undo)}><Undo2 />Undo</button></>}
      {run.state === 'done' && askable && run.kind === 'find' && !inFile && d?.kind !== 'apply' && <a className={d?.kind === 'none' ? 'main' : 'side'} href="#find" onClick={() => reuse(run, { source: 'ai', after: run.id })}><span>Ask for more</span></a>}
      {run.state === 'done' && d?.kind === 'none' && <a className="side" href="#check" onClick={() => reuse(run)}>Write my own</a>}
      {(run.state === 'failed' || run.state === 'stopped') && <Main href={run.kind === 'find' ? '#find' : '#check'} onClick={() => reuse(run)}>{run.state === 'failed' ? 'Change it' : 'Test again'}</Main>}
      {again && run.state === 'done' && <button className="side" type="button" onClick={again}><RotateCcw />Play again</button>}
    </div>

    {run.state !== 'failed' && <section className="fixes"><h2>{run.fixes.length === 1 ? 'The fix' : `All ${run.fixes.length} fixes`}</h2>
      <div className="grid">{ranked(run).map(f => <FixCard key={f.n} run={run} fix={f} best={f.n === (inFile ? run.applied!.fix : d?.pick)} />)}</div>
      {run.state === 'done' && <p className="foot">Passing every try is strong evidence, not proof. Read the change before you rely on it.</p>}</section>}
    {run.crash_report && <details><summary>About the crash</summary><p>Typing <code>{run.crash || 'nothing'}</code> into {run.file ?? 'the program'} caused this:</p><pre tabIndex={0}>{run.crash_report}</pre><h3>The program</h3><pre tabIndex={0}>{run.code}</pre></details>}
  </Page>
}

const Brackets = () => <span className="brackets" aria-hidden="true"><i /><i /><i /><i /></span>

function FixCard({ run, fix: f, best }: { run: Run; fix: Fix; best: boolean }) {
  const [picked, setPicked] = useState<number>()
  const done = f.state === 'done', line = changedLine(f)
  const first = f.marks ? Math.max(f.marks.indexOf('x'), f.marks.indexOf('d')) : -1
  const at = picked ?? (first >= 0 ? first : undefined), t = at === undefined ? null : tryStory(run, f, at)
  return <article className={`card fix${best ? ' best' : ''}${f.state === 'testing' || f.state === 'asking' ? ' busy' : ''}`}><Trace />{best && <Brackets />}
    <header><h3>Fix {f.n} <small>{from(f)}</small></h3>
      <p className="verdict">{done ? <Mark tone={f.result === 'held' ? 'good' : f.result === 'changed' ? 'ask' : 'bad'} /> : null}{label(f)}</p></header>
    <p className="line mono">{done ? line ?? 'No usable change' : <span className={`shimmer text${f.state === 'waiting' ? ' still' : ''}`} />}</p>
    {f.marks ? <><Dots marks={f.marks} label={describe(f.marks)} picked={at} onPick={setPicked} /><Key marks={f.marks} />
      <p className="tip" aria-live={picked === undefined ? 'off' : 'polite'}>{!t ? 'Tap a dot to see that try.' : <>Typed <code>{t.typed}</code>. {t.mark === 'x' ? <b>It crashed.</b>
        : t.mark === 'd' ? <>It said <code>{t.before}</code>, now it says <code>{t.now}</code>.</> : t.before === null ? <>It crashed before. Now it says <code>{t.now}</code>.</>
        : t.unstable ? <>The answer changes every time, so we skipped it.</> : <>It says <code>{t.now}</code>, same as before.</>}</>}</p></>
      : done ? <p className="none">{f.detail}</p> : <div className={`shimmer pic${f.state === 'waiting' ? ' still' : ''}`} />}
    {done && f.diff.length > 0 && <details><summary>See the change</summary><Diff lines={f.diff} />{f.report && <pre tabIndex={0}>{f.report}</pre>}{f.code && !best && <CopyButton text={f.code}>Copy this fix</CopyButton>}</details>}
  </article>
}
