import { type ReactNode, useEffect, useState } from 'react'
import { FileCheck, Square, Trash2, Undo2 } from 'lucide-react'
import { ApiError, LOCAL, type NewWeb, type Status, WEB_DEMO, type WebFix, type WebRow, type WebRun, api, words } from '../../web/src/api'
import { Get } from './Home'
import { CopyButton, Diff, Hall } from './ui'
import { fixFrom, fixLabel, rowLabel, story } from './words'

export function Page({ title, text, children }: { title: string; text?: ReactNode; children?: ReactNode }) {
  return <main id="main" tabIndex={-1} className="page"><div className="wrap"><h1>{title}</h1>{text && <p className="lead">{text}</p>}</div>{children}</main>
}
const Problem = ({ children }: { children?: string }) => children ? <p className="problem" role="alert">{children}</p> : null

/** Kept while the page is open, so going back never loses a pasted fix. Never written to disk. */
let draft: { app: string; source: NewWeb['source']; fix: string } = { app: '', source: 'scan', fix: '' }

export function Start({ status, problem: down }: { status: Status | null; problem: string }) {
  const [form, setForm] = useState(draft)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<{ field: string; text: string } | null>(null)
  const change = (x: Partial<typeof draft>) => { setForm(draft = { ...form, ...x }); setProblem(null) }
  if (!LOCAL) return <Page title="Check your app" text="This website can’t run your code, and you wouldn’t want it to."><div className="wrap get"><Get /><p><a href="#recording">See the recorded check</a></p></div></Page>
  const app = form.app || status?.apps[0]?.name || '', chosen = status?.apps.find(a => a.name === app)
  const err = (field: string) => problem?.field === field && <Problem>{problem.text}</Problem>
  const go = async () => {
    if (!app) return setProblem({ field: 'app', text: 'Put an app in the folder first.' })
    if (form.source === 'you' && !form.fix.trim()) return setProblem({ field: 'fix', text: 'Paste your fixed files.' })
    setBusy(true)
    try { location.hash = `run-${(await api.startWeb({ app, source: form.source, ...(form.source === 'you' ? { fix: form.fix } : {}), ...(form.source === 'ai' ? { ai: 2 } : {}) })).id}` }
    catch (e) { const field = e instanceof ApiError ? e.field : null; setProblem({ field: field && ['app', 'fix'].includes(field) ? field : 'all', text: words(e) }); setBusy(false) }
  }
  const pick = (source: NewWeb['source'], title: string, text: ReactNode, off = false) => <label className="pick"><input type="radio" name="source" checked={form.source === source} disabled={off} onChange={() => change({ source })} /><span><strong>{title}</strong><small>{text}</small></span></label>
  return <Page title="Check your app" text="Ben tries to break into a sealed copy. Your real app isn’t touched.">
    <form className="wrap form" noValidate onSubmit={e => { e.preventDefault(); void go() }}>
      <Problem>{down}</Problem>
      <div className="field"><label htmlFor="app">Which app?</label>
        <select id="app" value={app} onChange={e => change({ app: e.target.value })}>{status?.apps.length ? status.apps.map(a => <option key={a.name}>{a.name}</option>) : <option value="">No apps found</option>}</select>
        {err('app')}<small>Put your apps in <code>{status?.apps_folder || 'my-apps'}</code>.</small>
        {chosen && !chosen.mapped && <p className="notice">Ben needs a map of this app first. <a href={`#map-${encodeURIComponent(app)}`}>Make the map</a></p>}</div>
      <fieldset><legend>What should we do?</legend>
        {pick('scan', 'Find the ways in', 'Nothing is changed.')}
        {pick('ai', `Ask ${status?.maker ?? 'Claude'} for two fixes`, status && !status.ai ? <>Needs a key. <a href="https://github.com/aradhyap21/FIXED-OR-NOT/blob/main/docs/ENV_TEMPLATE.md">How to add one</a></> : 'Your app’s code is sent to them. Ben tests both fixes.', !status?.ai)}
        {pick('you', 'Test my own fix', 'Paste the files you changed.')}</fieldset>
      {form.source === 'you' && <div className="field"><label htmlFor="fix">Your fixed files</label>
        <textarea id="fix" rows={10} spellCheck={false} value={form.fix} placeholder={'FILE: app.py\n```\nthe whole fixed file\n```'} onChange={e => change({ fix: e.target.value })} />{err('fix')}
        <small>For each file, write <code>FILE:</code> and its name, then the whole file between two lines of <code>```</code>.</small></div>}
      {status && status.docker !== 'ready' && <p className="notice" role="status">{{ missing: 'Install Docker to run a check.', off: 'Start Docker to run a check, then come back to this page.', 'no-image': 'The sealed box is still downloading.' }[status.docker]}</p>}
      {err('all')}
      <p className="acts"><button className="btn main" type="submit" disabled={busy || status?.docker !== 'ready' || (chosen && !chosen.mapped)}>{busy ? 'Starting' : form.source === 'scan' ? 'Send Ben in' : 'Test the fixes'}</button><a className="btn" href="#history">Past checks</a></p>
    </form></Page>
}

export function Live({ id }: { id: string }) {
  const [run, setRun] = useState<WebRun>()
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)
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
  if (!run) return <Page title={problem ? 'Can’t open it' : 'Opening'} text={problem}>{problem && <p className="wrap acts"><a className="btn main" href="#check">Check an app</a></p>}</Page>
  const act = (fn: () => Promise<WebRun>) => async () => { setBusy(true); try { setRun(await fn()); setProblem('') } catch (e) { setProblem(words(e)) } finally { setBusy(false) } }
  return <Check run={run} problem={problem} busy={busy} stop={act(() => api.stopWeb(id))} apply={n => void act(() => api.applyWeb(id, n))()} undo={act(() => api.undoWeb(id))} />
}

export const Recording = () => <Check run={WEB_DEMO} note="A recording of a real check on the sample app. Both fixes were written by hand, and fix 2 is fix 1 with one extra comment." />

function Check({ run, note, problem, busy, stop, apply, undo }: { run: WebRun; note?: string; problem?: string; busy?: boolean; stop?: () => void; apply?: (n: number) => void; undo?: () => void }) {
  const { title, text } = story(run), b = run.baseline, d = run.decision, inApp = run.applied && !run.applied.undone
  const tested = run.fixes.filter(f => f.state === 'done' && f.result !== 'cant-run')
  const holes = b?.findings.filter(f => f.state === 'open') ?? []
  const ask = `My web app has these security holes. Fix the real causes and return whole files.\nFor each file, write a line "FILE: path", then the whole file in a fenced code block.\n\n${holes.map(f => `- ${f.title}: ${f.detail}`).join('\n')}`
  const held = run.fixes.find(f => f.n === d?.pick && f.result === 'held')
  return <Page title={title} text={text}>
    <div className="wrap acts-wrap">
      {note && <p className="notice">{note}</p>}<Problem>{problem || (run.state === 'done' ? run.error?.text : '')}</Problem>
      <p className="sr" role="status">{title}. {text}</p>
      <p className="acts">
        {run.state === 'working' && stop && <button className="btn" type="button" disabled={busy} onClick={stop}><Square aria-hidden="true" />Stop</button>}
        {run.state === 'done' && !inApp && held && apply && run.app && <button className="btn main" type="button" disabled={busy} onClick={() => apply(held.n)}><FileCheck aria-hidden="true" />Put in fix {held.n}</button>}
        {inApp && undo && <button className="btn" type="button" disabled={busy} onClick={undo}><Undo2 aria-hidden="true" />Undo</button>}
        {run.state === 'done' && holes.length > 0 && !held && <CopyButton main text={ask}>Copy for your AI</CopyButton>}
        {run.state !== 'working' && <a className="btn" href="#check">{note ? 'Check your app' : 'Check again'}</a>}
      </p>
      {run.state === 'working' && !b && <div className="wait" aria-hidden="true" />}
    </div>
    {b && b.findings.length > 0 && <Hall run={run} fixes={tested} />}
    {run.fixes.length > 0 && <section className="wrap fixes"><h2>{run.fixes.length === 1 ? 'The fix' : 'The fixes'}</h2>{run.fixes.map(f => <Fix key={f.n} f={f} best={f.n === d?.pick && f.result === 'held'} />)}</section>}
    {b?.app_log && <div className="wrap"><details><summary>What the app printed</summary><pre tabIndex={0}>{b.app_log}</pre></details></div>}
  </Page>
}

const Fix = ({ f, best }: { f: WebFix; best: boolean }) => <article className="fix"><h3>Fix {f.n} <small>{fixFrom(f)}{best ? ', changes the least' : ''}</small></h3>
  <p><strong>{fixLabel(f)}</strong> {f.state === 'done' && f.detail}</p>
  {f.diff.length > 0 && <details><summary>See the change</summary><Diff lines={f.diff} /></details>}
  {Object.entries(f.changes).map(([file, text]) => <CopyButton key={file} text={text}>{`Copy ${file}`}</CopyButton>)}</article>

export function MapApp({ name }: { name: string }) {
  const [prompt, setPrompt] = useState(''), [problem, setProblem] = useState('')
  useEffect(() => { api.mapPrompt(name).then(setPrompt, e => setProblem(words(e))) }, [name])
  return <Page title="Make a map" text="The map says how to start your app, how to sign up, and what it keeps."><div className="wrap get"><Problem>{problem}</Problem>
    <p>Paste this request into your own AI tool. Read what it gives back, then save it as <code>fixed-or-not.json</code> in the folder of {name}. The request includes your app’s code.</p>
    {prompt && <><pre className="tall" tabIndex={0}>{prompt}</pre><p className="acts"><CopyButton main text={prompt}>Copy the request</CopyButton><a className="btn" href="#check">Back</a></p></>}</div></Page>
}

export function History() {
  const [rows, setRows] = useState<WebRow[]>(), [problem, setProblem] = useState(''), [sure, setSure] = useState('')
  const load = () => api.webruns().then(setRows, e => setProblem(words(e)))
  useEffect(() => { if (LOCAL) void load() }, [])
  const remove = async (id: string) => { try { await api.removeWeb(id); setSure(''); await load() } catch (e) { setProblem(words(e)) } }
  return <Page title="Past checks" text={LOCAL ? 'They stay on this computer.' : 'Your checks are kept on your own computer, so there are none here.'}><div className="wrap"><Problem>{problem}</Problem>
    {!LOCAL || rows?.length === 0 ? <p className="acts"><a className="btn main" href={LOCAL ? '#check' : '#recording'}>{LOCAL ? 'Check an app' : 'See the recording'}</a></p>
      : <ul className="past">{rows?.map(r => <li key={r.id}><a href={`#run-${r.id}`}><strong>{r.app ?? 'Sample app'}</strong><span>{rowLabel(r)}</span><time dateTime={r.created}>{new Date(r.created).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })}</time></a>
        {r.state !== 'working' && <button className="btn" type="button" onBlur={() => setSure('')} onClick={() => sure === r.id ? void remove(r.id) : setSure(r.id)}><Trash2 aria-hidden="true" />{sure === r.id ? r.applied ? 'Delete, and lose Undo?' : 'Really delete?' : 'Delete'}</button>}</li>)}</ul>}
  </div></Page>
}
