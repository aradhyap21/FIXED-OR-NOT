import { useEffect, useState } from 'react'
import { ApiError, DEMOS, DEMO_LIST, LOCAL, type DemoName, type Run, type Status, api, words } from './api'
import { Main, Page } from './ui'

type Draft = { file: string | null; code: string; crash: string; works: string; fix: string; source: 'ai' | 'you' | 'example'; demo: DemoName; auto: boolean; after?: string; loaded: boolean; problem?: { field: string; text: string } }
const { code: SAMPLE, crash: CRASH, works: WORKS } = DEMOS.agree
const empty: Draft = { file: null, code: '', crash: '', works: '', fix: '', source: 'example', demo: 'agree', auto: false, loaded: false }
/** Kept while the page is open, so going back never loses work. Never written to disk. */
let draft = empty

/** Goes back to the form with everything from an earlier test filled in. */
export function reuse(run: Run, change: Partial<Draft> = {}) {
  const mine = run.fixes.find(f => f.source === 'you')?.code
  draft = { ...draft, file: run.file, code: run.code, crash: run.crash, works: run.works ?? '', fix: mine ?? draft.fix, auto: run.auto, loaded: true, after: undefined,
    source: run.practice ? 'example' : mine ? 'you' : 'ai', problem: run.error ?? undefined, ...change }
}

const FIELDS = ['code', 'crash', 'works', 'fix']

export function Form({ kind, status }: { kind: 'find' | 'check'; status: Status | null }) {
  const [d, setD] = useState(() => LOCAL ? draft : { ...draft, file: 'price.c', code: SAMPLE, crash: CRASH, works: WORKS ?? '', source: 'example' as const })
  const [busy, setBusy] = useState(false)
  const set = (change: Partial<Draft>) => setD(old => draft = { ...old, problem: undefined, ...change })
  const find = kind === 'find', example = find && d.source === 'example'
  const ready = !LOCAL || status?.docker === 'ready'

  const open = async (name: string) => {
    try {
      const { code } = await api.file(name)
      set({ file: name, code, after: undefined, ...(code === SAMPLE && !d.crash ? { crash: CRASH, works: WORKS ?? '' } : {}) })
    } catch (e) { set({ problem: { field: 'code', text: words(e) } }) }
  }
  useEffect(() => {
    if (!LOCAL || !status || draft.loaded) return
    set({ loaded: true, source: status.ai ? 'ai' : 'example' })
    if (status.files[0]) void open(status.files[0])
  }, [status])  // eslint-disable-line

  const upload = async (f?: File) => {
    if (!f) return
    if (!f.name.endsWith('.c')) return set({ problem: { field: 'code', text: 'Pick a file that ends in .c' } })
    if (f.size > 40_000) return set({ problem: { field: 'code', text: 'That file is too long. The limit is 40 KB.' } })
    const code = (await f.text()).replaceAll('\r\n', '\n')
    if (/[\0\uFFFD]/.test(code)) return set({ problem: { field: 'code', text: 'That file isn’t plain text.' } })
    set({ file: null, code, auto: false })
  }

  const go = async () => {
    if (!LOCAL) { location.hash = `demo-${d.demo}`; return }
    const missing = example ? null : !d.code.trim() ? { field: 'code', text: 'Add the program first.' }
      : (!find || d.source === 'you') && !d.fix.trim() ? { field: 'fix', text: 'Paste the fixed program.' } : null
    if (missing) { set({ problem: missing }); document.getElementById(missing.field)?.focus(); return }
    setBusy(true)
    try {
      const program = example ? { code: SAMPLE, file: d.code === SAMPLE ? d.file : null, crash: CRASH, works: WORKS } : { code: d.code, file: d.file, crash: d.crash, works: d.works || null }
      const run = await api.start({ kind, ...program, ...(example ? { practice: d.demo } : !find || d.source === 'you' ? { fix: d.fix } : { ai: 4, ...(d.after ? { after: d.after } : {}) }), ...(find ? { auto: d.auto && !!program.file } : {}) })
      location.hash = `run-${run.id}`
    } catch (e) {
      const field = e instanceof ApiError && e.field && FIELDS.includes(e.field) ? e.field : e instanceof ApiError && e.field === 'file' ? 'code' : 'all'
      set({ problem: { field, text: words(e) } }); setBusy(false)
      document.getElementById(field)?.focus()
    }
  }
  const problem = (field: string) => d.problem?.field === field && <span className="problem" role="alert" id={`${field}-problem`}>{d.problem.text}</span>
  const bad = (field: string) => d.problem?.field === field ? { 'aria-invalid': true, 'aria-describedby': `${field}-problem` } : {}
  const canAuto = LOCAL && (example ? d.code === SAMPLE && !!d.file : !!d.file)

  return <Page title={find ? 'Fix a program' : 'Check a fix'} text={find ? 'We try each fix on its own copy. Your real file isn’t touched while we test.' : 'Paste the program before and after. We’ll see if the crash is gone, and if anything else broke.'}>
    <form className="form" noValidate onSubmit={e => { e.preventDefault(); void go() }}>
      <div className="col">
        <div className="field"><label htmlFor="code">{find ? 'Program' : 'Before'}</label>
          {LOCAL && !example && <div className="pickers">
            <select aria-label="Choose a file" value={d.file ?? ''} onChange={e => e.target.value ? void open(e.target.value) : set({ file: null, code: '', auto: false })}>
              <option value="">Paste my own</option>{status?.files.map(f => <option key={f}>{f}</option>)}{d.file && !status?.files.includes(d.file) && <option>{d.file}</option>}</select>
            <label className="side file">Open a file<input type="file" accept=".c" onChange={e => { void upload(e.target.files?.[0]); e.target.value = '' }} /></label></div>}
          <textarea id="code" className="code" rows={find ? 16 : 12} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" placeholder="Paste one whole C file" maxLength={40_000}
            readOnly={!LOCAL || example || !!d.file} value={example ? SAMPLE : d.code} onChange={e => set({ code: e.target.value })} {...bad('code')} />
          {problem('code')}{LOCAL && !example && d.file && <small>From your folder. Edit it there, then choose it again.</small>}</div>
        {!find && <Fixed value={LOCAL ? d.fix : DEMOS.agree.fixes[0].code!} label="After" set={fix => set({ fix })} locked={!LOCAL}>{problem('fix')}</Fixed>}
      </div>
      <div className="col">
        <div className="field"><label htmlFor="crash">What makes it crash?</label>
          <input id="crash" className="code" spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" maxLength={200} readOnly={!LOCAL || example} value={example ? CRASH : d.crash} onChange={e => set({ crash: e.target.value })} {...bad('crash')} />
          {problem('crash') || <small>What you type into the program. Use \n for Enter.</small>}</div>
        <div className="field"><label htmlFor="works">What works today? <small>Optional</small></label>
          <input id="works" className="code" spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" maxLength={200} readOnly={!LOCAL || example} value={example ? WORKS ?? '' : d.works} onChange={e => set({ works: e.target.value })} {...bad('works')} />
          {problem('works') || <small>We make sure this stays the same.</small>}</div>
        {find && <fieldset className="field"><legend>Whose fixes?</legend>
          <Pick name="source" on={d.source === 'ai'} disabled={!LOCAL || !status?.ai} pick={() => set({ source: 'ai' })} title="Ask an AI for 4"
            text={!LOCAL ? 'Works in the app on your computer.' : status?.ai ? `Sends this program to ${status.maker}. ${status.used} of ${status.limit} calls used today.` : <>Needs a key. <a href="#setup">Set it up</a></>} />
          <Pick name="source" on={d.source === 'you'} disabled={!LOCAL} pick={() => set({ source: 'you' })} title="Use mine" text={LOCAL ? 'Stays on this computer.' : 'Works in the app on your computer.'} />
          {d.source === 'you' && LOCAL && <Fixed value={d.fix} label="Your fix" set={fix => set({ fix })}>{problem('fix')}</Fixed>}
          <Pick name="source" on={d.source === 'example'} pick={() => set({ source: 'example' })} title="Show me an example" text="Uses price.c and fixes we wrote." />
          {example && <select aria-label="Which example" value={d.demo} onChange={e => set({ demo: e.target.value as DemoName })}>{DEMO_LIST.map(x => <option key={x.name} value={x.name}>{x.title}</option>)}</select>}
        </fieldset>}
        {find && LOCAL && <div className="field"><Pick type="checkbox" on={d.auto && canAuto} disabled={!canAuto} pick={() => set({ auto: !d.auto })} title="Put it in for me"
          text={canAuto ? 'Only if two different fixes agree on every try. You can undo it.' : 'Choose a file from your folder to use this.'} /></div>}
        {LOCAL && status && !ready && <p className="notice" role="status">{status.docker === 'missing' ? 'Install Docker to run tests.' : status.docker === 'off' ? 'Start Docker to run tests.' : 'The test compiler is still missing.'} <a href="#setup">See setup</a></p>}
        {problem('all')}{problem('source')}{d.problem && ['ai', 'sandbox', 'app', 'file'].includes(d.problem.field) && <span className="problem" role="alert">{d.problem.text}</span>}
        {!LOCAL && !find ? <p className="notice">This site can’t run programs. <a href="#setup">Get the app</a> to check your own fix.</p>
          : <div className="acts"><Main type="submit" disabled={busy || !ready}>{busy ? 'Starting' : !LOCAL ? 'Play the recording' : find ? 'Test the fixes' : 'Test this fix'}</Main></div>}
      </div>
    </form></Page>
}

function Fixed({ value, set, label, locked, children }: { value: string; set: (v: string) => void; label: string; locked?: boolean; children?: React.ReactNode }) {
  return <div className="field"><label htmlFor="fix">{label}</label>
    <textarea id="fix" className="code" rows={12} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" maxLength={40_000} placeholder="Paste the whole fixed file" readOnly={locked} value={value} onChange={e => set(e.target.value)} />{children}</div>
}

function Pick({ type = 'radio', name, on, disabled, pick, title, text }: { type?: 'radio' | 'checkbox'; name?: string; on: boolean; disabled?: boolean; pick: () => void; title: string; text: React.ReactNode }) {
  return <div className="pick"><label><input type={type} name={name} checked={on} disabled={disabled} onChange={pick} /><span>{title}</span></label><small>{text}</small></div>
}
