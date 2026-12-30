import { useEffect, useState } from 'react'
import { FileCheck, RotateCcw, ShieldAlert, ShieldCheck, Square, Trash2, Undo2 } from 'lucide-react'
import { ApiError, type Finding, LOCAL, type NewWeb, type Status, WEB_DEMO, type WebFix, type WebRow, type WebRun, api, untried, words } from './api'
import { CopyButton, Diff, Main, Mark, Page, Sent, Tilt, type Tone, Trace } from './ui'

const sev = (s: Finding['state']): Tone => s === 'open' ? 'bad' : s === 'safe' ? 'good' : 'plain'
const fixTone = (r: WebFix['result']): Tone => r === 'held' ? 'good' : r === 'open' ? 'ask' : 'bad'

/** Kept while the page is open so going back never loses the choices. Never written to disk. */
let draft: { app: string; source: NewWeb['source']; fix: string } = { app: '', source: 'scan', fix: '' }

function webStory(run: WebRun): { title: string; text: string; tone: Tone } {
  const b = run.baseline, open = b?.open.length ?? 0, app = run.app ?? 'the app'
  const missed = untried(b?.findings.filter(f => f.state === 'skipped').length ?? 0)
  if (run.state === 'working') return { title: 'Checking', tone: 'plain', text: run.step === 'attacking' ? 'Two made-up users are trying to break in. Your app runs in a sealed box with no internet.' : 'Trying each fix on its own fresh copy, then breaking in again.' }
  if (run.state === 'stopped') return { title: 'Stopped', tone: 'plain', text: 'You stopped this check. Nothing in your app was changed.' }
  if (run.state === 'failed') return { title: 'Can’t check it', tone: 'bad', text: run.error?.text ?? 'Something went wrong.' }
  if (run.applied?.undone) return { title: 'Put back', tone: 'plain', text: `${app} is back to how it was.` }
  if (run.applied) return { title: 'The fix is in', tone: 'good', text: `Fix ${run.applied.fix} is now in ${app}.${run.applied.by === 'auto' ? ' Two fixes agreed, so it went in on its own. You can undo it.' : ''}` }
  const d = run.decision
  if (d?.kind === 'scan') return open ? { title: 'What we found', tone: 'bad', text: `${open} way${open === 1 ? '' : 's'} in. Ask for a fix, or paste your own and check it.${missed}` }
    : missed ? { title: 'Not all tried', tone: 'ask', text: `Nothing got in, but${missed} Check the map.` } : { title: 'Nothing got in', tone: 'good', text: 'None of the break-ins worked. That’s strong evidence, not proof.' }
  if (d?.kind === 'apply') return { title: 'Found a safe fix', tone: 'good', text: `Two fixes closed all ${open} and agreed. Fix ${d.pick} changes the least.${missed}` }
  if (d?.kind === 'ask') return { title: 'You decide', tone: 'ask', text: `One fix closed everything, but only one, so read the change before you trust it.${missed}` }
  return { title: 'No fix held', tone: 'bad', text: `Nothing closed every way in. ${app} is as it was.` }
}

const Brackets = () => <span className="brackets" aria-hidden="true"><i /><i /><i /><i /></span>

function FindingRow({ f }: { f: Finding }) {
  return <li className="card finding"><Trace />
    <p className="verdict"><Mark tone={sev(f.state)} /><strong>{f.title}</strong></p>
    <small>{f.kind}</small>
    <p className="line">{f.detail}</p>
    {(f.request || f.response) && <details><summary>What was tried</summary>
      {f.request && <p className="mono">→ {f.request}</p>}{f.response && <p className="mono">← {f.response}</p>}</details>}
  </li>
}

function Findings({ findings }: { findings: Finding[] }) {
  const open = findings.filter(f => f.state === 'open'), safe = findings.filter(f => f.state === 'safe'), skipped = findings.filter(f => f.state === 'skipped')
  return <section className="fixes">
    {open.length > 0 && <><h2><ShieldAlert aria-hidden="true" /> {open.length} got in</h2>
      <ul className="grid">{open.map(f => <FindingRow key={f.id} f={f} />)}</ul></>}
    {safe.length > 0 && <><h2><ShieldCheck aria-hidden="true" /> {safe.length} held</h2>
      <ul className="grid">{safe.map(f => <FindingRow key={f.id} f={f} />)}</ul></>}
    {skipped.length > 0 && <><h2>{skipped.length} not tried</h2>
      <ul className="grid">{skipped.map(f => <FindingRow key={f.id} f={f} />)}</ul></>}
  </section>
}

function label(f: WebFix) {
  if (f.state !== 'done') return { waiting: 'Waiting', asking: 'Asking Claude', testing: 'Testing' }[f.state]
  return { held: 'Held up', open: `${f.still.length} not closed`, 'broke-more': 'Opened a new way in', 'broke-app': 'Broke the app', 'cant-run': 'Can’t run' }[f.result ?? 'cant-run']
}
const fixFrom = (f: WebFix) => ({ ai: 'from Claude', you: 'yours', example: 'example' })[f.source]

function FixCard({ fix: f, best }: { fix: WebFix; best: boolean }) {
  const done = f.state === 'done'
  return <article className={`card fix${best ? ' best' : ''}${f.state === 'testing' || f.state === 'asking' ? ' busy' : ''}`}><Trace />{best && <Brackets />}
    <header><h3>Fix {f.n} <small>{fixFrom(f)}</small></h3>
      <p className="verdict">{done && <Mark tone={fixTone(f.result)} />}{label(f)}</p></header>
    <p className="line">{done ? f.detail : <span className="shimmer text" />}</p>
    {done && f.result === 'held' && <p className="none">Closed: {f.closed.length}. Files changed: {f.files.join(', ') || 'none'}.</p>}
    {done && f.diff.length > 0 && <details><summary>See the change</summary><Diff lines={f.diff} />
      {Object.entries(f.changes).map(([rel, text]) => <CopyButton key={rel} text={text}>{`Copy ${rel}`}</CopyButton>)}</details>}
  </article>
}

type Acts = { stop: () => void; apply: (n: number) => Promise<void>; undo: () => Promise<void>; again?: () => void }

function AppView({ run, note, problem, stop, apply, undo, again }: { run: WebRun; note?: string; problem?: string } & Acts) {
  const { title, text, tone } = webStory(run), d = run.decision, b = run.baseline
  const [busy, setBusy] = useState(false)
  const inApp = run.applied && !run.applied.undone
  const pick = run.fixes.find(f => f.n === (inApp ? run.applied!.fix : d?.pick))
  const canApply = LOCAL && !run.example && run.app
  const openHoles = b?.findings.filter(f => f.state === 'open') ?? []
  const wait = async (fn: () => Promise<void>) => { setBusy(true); try { await fn() } finally { setBusy(false) } }
  const forAI = `My web app has these security holes. Fix the real causes and return whole files.\n\n` + openHoles.map(f => `- ${f.title}: ${f.detail}`).join('\n')
  return <Page title={title} text={text} tone={tone} className="run">
    {note && <p className="notice">{note}</p>}
    {problem && <p className="problem" role="alert">{problem}</p>}
    {run.error && run.state === 'done' && <p className="problem">{run.error.text}</p>}
    <p className="sr" role="status">{run.state === 'working' ? 'Checking' : `${title}. ${text}`}</p>

    <div className="acts">
      {run.state === 'working' && <button className="side" type="button" onClick={stop}><Square />{note ? 'Skip to the end' : 'Stop'}</button>}
      {run.state === 'done' && !inApp && pick && pick.result === 'held' && (canApply
        ? <Sent main icon={<FileCheck />} done={false} sent="In your app" disabled={busy} onClick={() => void wait(() => apply(pick.n))}>{`Put fix ${pick.n} in ${run.app}`}</Sent>
        : <CopyButton main text={Object.values(pick.changes)[0] ?? ''}>Copy the fix</CopyButton>)}
      {inApp && <><Sent icon={<FileCheck />} done sent="In your app" onClick={() => {}}>In your app</Sent>
        <button className="side" type="button" disabled={busy} onClick={() => void wait(undo)}><Undo2 />Undo</button></>}
      {run.state === 'done' && d?.kind === 'scan' && openHoles.length > 0 && !inApp && <>
        {LOCAL && <a className="main" href={`#app?app=${encodeURIComponent(run.app ?? '')}&source=ai`}><span>Ask Claude to fix it</span></a>}
        <CopyButton main={!LOCAL} text={forAI}>Copy the holes for your AI</CopyButton></>}
      {again && run.state === 'done' && <button className="side" type="button" onClick={again}><RotateCcw />Play again</button>}
    </div>

    {run.fixes.length > 0 && <section className="fixes"><h2>{run.fixes.length === 1 ? 'The fix' : `All ${run.fixes.length} fixes`}</h2>
      <div className="grid">{run.fixes.map(f => <FixCard key={f.n} fix={f} best={f.n === (inApp ? run.applied!.fix : d?.pick)} />)}</div>
      <p className="foot">A fix only holds when every way in is closed, no new one opens, and Ann can still use her own notes. Passing is strong evidence, not proof.</p></section>}

    {b && <Findings findings={b.findings} />}
    {b?.app_log && <details><summary>The app’s log</summary><pre tabIndex={0}>{b.app_log}</pre></details>}
  </Page>
}

export function AppLive({ id }: { id: string }) {
  const [run, setRun] = useState<WebRun>()
  const [problem, setProblem] = useState('')
  useEffect(() => {
    let on = true, t = 0
    const look = async () => {
      try {
        const r = await api.webrun(id)
        if (!on) return
        setRun(r); setProblem('')
        if (r.state === 'working') t = window.setTimeout(look, 700)
      } catch (e) {
        if (!on) return
        setProblem(words(e))
        if (!(e instanceof ApiError) || e.status === 0) t = window.setTimeout(look, 3000)
      }
    }
    void look()
    return () => { on = false; clearTimeout(t) }
  }, [id])
  if (!run) return problem ? <Page title="Can’t open it" text={problem}><div className="acts"><Main href="#app">Check an app</Main></div></Page> : <Page title="Opening"><div className="shimmer block" /></Page>
  const act = (fn: () => Promise<WebRun>) => async () => { try { setRun(await fn()); setProblem('') } catch (e) { setProblem(words(e)) } }
  return <AppView run={run} problem={problem} stop={act(() => api.stopWeb(id))} apply={n => act(() => api.applyWeb(id, n))()} undo={act(() => api.undoWeb(id))} />
}

export function AppDemo() {
  const [run, setRun] = useState<WebRun>(WEB_DEMO)
  return <AppView run={run} note="A recording of a real check on the sample app. No real app is changed here."
    stop={() => {}} apply={async n => setRun(r => ({ ...r, applied: { fix: n, by: 'you', at: '', undone: false } }))}
    undo={async () => setRun(r => ({ ...r, applied: r.applied && { ...r.applied, undone: true } }))} again={() => setRun({ ...WEB_DEMO, applied: null })} />
}

export function AppStart({ status }: { status: Status | null }) {
  const params = new URLSearchParams(location.hash.split('?')[1] ?? '')
  const [app, setApp] = useState(params.get('app') || draft.app || (status?.apps[0]?.name ?? ''))
  const [source, setSource] = useState<NewWeb['source']>((params.get('source') as NewWeb['source']) || draft.source)
  const [fix, setFix] = useState(draft.fix)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<{ field: string; text: string } | null>(null)
  useEffect(() => { draft = { app, source, fix } }, [app, source, fix])
  useEffect(() => { if (status && !app && status.apps[0]) setApp(status.apps[0].name) }, [status, app])

  const chosen = status?.apps.find(a => a.name === app)
  const go = async () => {
    if (!LOCAL) { location.hash = 'app-demo'; return }
    if (!app) { setProblem({ field: 'app', text: 'Choose an app first.' }); return }
    if (source === 'you' && !fix.trim()) { setProblem({ field: 'fix', text: 'Paste your fixed files.' }); return }
    setBusy(true)
    try {
      const run = await api.startWeb({ app, source, ...(source === 'you' ? { fix } : {}), ...(source === 'ai' ? { ai: 2 } : {}) })
      location.hash = `app-run-${run.id}`
    } catch (e) {
      setProblem({ field: e instanceof ApiError ? (e.field ?? 'all') : 'all', text: words(e) }); setBusy(false)
    }
  }
  const err = (field: string) => problem?.field === field && <span className="problem" role="alert">{problem.text}</span>

  return <Page title="Is your app safe?" text={LOCAL ? 'Pick an app. Two made-up users try to break in on a sealed copy. Your real app isn’t touched.' : 'See a real check run on a sample app with the usual holes.'}>
    {!LOCAL ? <div className="acts"><Main onClick={go}>See it work</Main><a className="side" href="#app-demo">Watch the recording</a></div>
      : <form className="form" noValidate onSubmit={e => { e.preventDefault(); void go() }}>
        <div className="col">
          <div className="field"><label htmlFor="app">Which app?</label>
            <select id="app" value={app} onChange={e => setApp(e.target.value)}>
              {!status?.apps.length && <option value="">No apps found</option>}
              {status?.apps.map(a => <option key={a.name} value={a.name}>{a.name}{a.mapped ? '' : ' (needs a map)'}</option>)}
            </select>
            {err('app')}
            <small>Apps live in <code>{status?.apps_folder || 'my-apps'}</code>. Clone or copy an app in there.</small>
            {chosen && !chosen.mapped && <p className="notice">This app has no <code>fixed-or-not.json</code> yet. <a href={`#app-map-${encodeURIComponent(app)}`}>Make one</a> so the check knows how to use it.</p>}
          </div>
          {source === 'you' && <div className="field"><label htmlFor="fix">Your fixed files</label>
            <textarea id="fix" className="code" rows={12} spellCheck={false} placeholder={'FILE: app.py\n```\n<the whole fixed file>\n```'} value={fix} onChange={e => setFix(e.target.value)} />
            {err('fix')}<small>For each file: a line <code>FILE: path</code>, then the whole file in a fenced block.</small></div>}
        </div>
        <div className="col">
          <fieldset className="field"><legend>What should we do?</legend>
            <Pick on={source === 'scan'} set={() => setSource('scan')} title="Just check it" text="Find the ways in. Change nothing." />
            <Pick on={source === 'ai'} set={() => setSource('ai')} disabled={!status?.ai} title="Check, then let Claude fix it"
              text={status?.ai ? `Claude writes two fixes and we test both.` : <>Needs a key. <a href="#setup">Set it up</a></>} />
            <Pick on={source === 'you'} set={() => setSource('you')} title="Check my own fix" text="Paste your fixed files and we test them." />
          </fieldset>
          {err('all')}
          {status && status.docker !== 'ready' && <p className="notice" role="status">{status.docker === 'missing' ? 'Install Docker to run checks.' : status.docker === 'off' ? 'Start Docker to run checks.' : 'The test box is still downloading.'} <a href="#setup">See setup</a></p>}
          <div className="acts"><Main type="submit" disabled={busy || status?.docker !== 'ready'}>{busy ? 'Starting' : source === 'scan' ? 'Check my app' : 'Check and fix'}</Main></div>
        </div>
      </form>}
  </Page>
}

function Pick({ on, set, disabled, title, text }: { on: boolean; set: () => void; disabled?: boolean; title: string; text: React.ReactNode }) {
  return <div className="pick"><label><input type="radio" name="source" checked={on} disabled={disabled} onChange={set} /><span>{title}</span></label><small>{text}</small></div>
}

export function AppMap({ name }: { name: string }) {
  const [prompt, setPrompt] = useState('')
  const [problem, setProblem] = useState('')
  useEffect(() => { if (LOCAL) api.mapPrompt(name).then(setPrompt, e => setProblem(words(e))) }, [name])
  return <Page title="Map your app" text="The check needs a small map of your app: how to start it, how to sign up, and what it keeps." wide={false}>
    {problem && <p className="problem" role="alert">{problem}</p>}
    <p>Save a file called <code>fixed-or-not.json</code> in the app’s folder. You can write it by hand, or paste the request below into your own AI tool and save what it gives back.</p>
    {prompt && <><pre tabIndex={0}>{prompt}</pre><CopyButton text={prompt}>Copy the request</CopyButton></>}
    <div className="acts"><Main href="#app">Back to the check</Main></div>
  </Page>
}

const outcome = (r: WebRow): [Tone, string] => r.state === 'working' ? ['plain', 'Checking now'] : r.state === 'failed' ? ['bad', 'Couldn’t check'] : r.state === 'stopped' ? ['plain', 'Stopped']
  : r.applied ? ['good', 'Fix is in'] : r.decision === 'apply' ? ['good', 'Found a fix'] : r.decision === 'ask' ? ['ask', 'You decide'] : r.decision === 'none' ? ['bad', 'No fix held'] : r.open ? ['bad', `${r.open} got in`] : r.skipped ? ['ask', 'Not all tried'] : ['good', 'Nothing got in']
const when = (iso: string) => iso ? new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : 'Recorded'

export function AppHistory() {
  const [rows, setRows] = useState<WebRow[]>()
  const [problem, setProblem] = useState('')
  const [sure, setSure] = useState('')
  const load = () => api.webruns().then(setRows, e => setProblem(words(e)))
  useEffect(() => { if (LOCAL) void load() }, [])
  const remove = async (id: string) => { try { await api.removeWeb(id); setSure(''); await load() } catch (e) { setProblem(words(e)) } }
  if (!LOCAL) return <Page title="App checks" text="In the app, your last checks are kept here."><div className="acts"><Main href="#app-demo">See a recorded check</Main></div></Page>
  return <Page title="App checks" text="Your last checks. They stay on this computer.">
    {problem && <p className="problem" role="alert">{problem}</p>}
    {!rows ? !problem && <div className="shimmer block" /> : !rows.length ? <div className="acts"><Main href="#app">Check an app</Main></div>
      : <ul className="grid three">{rows.map(r => { const [tone, text] = outcome(r)
        return <li key={r.id} className="past"><Tilt href={`#app-run-${r.id}`}><h2>{r.app ?? 'Example'}</h2>
          <p className="verdict"><Mark tone={tone} />{text}</p>
          <p>{r.open ? `${r.open} got in` : 'Nothing got in'}{r.held ? `, ${r.held} fix${r.held === 1 ? '' : 'es'} held` : ''}</p><small>{when(r.created)}</small></Tilt>
          {r.state !== 'working' && <button className="side small" type="button" onBlur={() => setSure('')} onClick={() => sure === r.id ? void remove(r.id) : setSure(r.id)}><Trash2 />{sure === r.id ? r.applied ? 'Delete, and lose Undo?' : 'Really delete?' : 'Delete'}</button>}</li> })}</ul>}
  </Page>
}
