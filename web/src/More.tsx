import { useEffect, useState } from 'react'
import { Trash2 } from 'lucide-react'
import { DEMOS, DEMO_LIST, LOCAL, type Row, type Status, api, words } from './api'
import { plural } from './run'
import { CopyButton, Main, Mark, Page, Tilt, type Tone } from './ui'

const outcome = (r: Row): [Tone, string] => r.state === 'working' ? ['plain', 'Testing now'] : r.state === 'failed' ? ['bad', 'Couldn’t test'] : r.state === 'stopped' ? ['plain', 'Stopped']
  : r.applied ? ['good', 'In your file'] : r.kind === 'check' ? r.held ? ['good', 'It held up'] : ['bad', 'Didn’t hold up'] : r.decision === 'none' ? ['bad', 'No fix yet'] : r.decision === 'ask' ? ['ask', 'You decide'] : ['good', 'Found a fix']

const when = (iso: string) => iso ? new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : 'Recorded'

export function History() {
  const [rows, setRows] = useState<Row[]>()
  const [problem, setProblem] = useState('')
  const [sure, setSure] = useState('')
  const load = () => api.runs().then(setRows, e => setProblem(words(e)))
  useEffect(() => { if (LOCAL) void load() }, [])
  const remove = async (id: string) => { try { await api.remove(id); setSure(''); await load() } catch (e) { setProblem(words(e)) } }
  if (!LOCAL) return <Page title="History" text="In the app, your last 50 tests are kept here. These three are recordings.">
    <div className="grid three">{DEMO_LIST.map(d => <Tilt key={d.name} href={`#demo-${d.name}`}><h2>{d.title}</h2><p>{plural(DEMOS[d.name].fixes.length, 'fix', 'fixes')} on price.c</p></Tilt>)}</div></Page>
  return <Page title="History" text="Your last 50 tests. They stay on this computer.">
    {problem && <p className="problem" role="alert">{problem}</p>}
    {!rows ? !problem && <div className="shimmer block" /> : !rows.length ? <div className="acts"><Main href="#find">Fix a program</Main></div>
      : <ul className="grid three">{rows.map(r => {
        const [tone, text] = outcome(r)
        return <li key={r.id} className="past"><Tilt href={`#run-${r.id}`}><h2>{r.file ?? 'Pasted program'}</h2><p className="verdict"><Mark tone={tone} />{text}</p>
          <p>{plural(r.fixes, 'fix', 'fixes')}, crash on <code>{r.crash || 'nothing'}</code></p><small>{when(r.created)}</small></Tilt>
          {r.state !== 'working' && <button className="side small" type="button" onBlur={() => setSure('')} onClick={() => sure === r.id ? void remove(r.id) : setSure(r.id)}><Trash2 />{sure === r.id ? r.applied ? 'Delete, and lose Undo?' : 'Really delete?' : 'Delete'}</button>}</li>
      })}</ul>}</Page>
}

export function Setup({ status, again, problem }: { status: Status | null; again: () => void; problem: string }) {
  const start = 'git clone https://github.com/aradhyap21/FIXED-OR-NOT\ncd FIXED-OR-NOT\npython -m fakefix start'
  if (!LOCAL) return <Page title="Get the app" text="It runs on your computer, so your code never has to leave it." wide={false}>
    <ol className="setup">
      <li><h2>Install three things</h2><p><a href="https://www.python.org/downloads/">Python 3.11 or newer</a>, <a href="https://nodejs.org/">Node 22</a> and <a href="https://www.docker.com/products/docker-desktop/">Docker</a>. Then start Docker.</p></li>
      <li><h2>Start the app</h2><pre tabIndex={0}>{start}</pre><CopyButton text={start}>Copy</CopyButton></li>
      <li><h2>Open the link</h2><p>The terminal prints a private link. The first start downloads a compiler, so give it a few minutes.</p></li></ol></Page>
  const docker = status?.docker
  return <Page title="Setup" text="What the app needs on this computer." wide={false}>
    {problem && <p className="problem" role="alert">{problem}</p>}
    {!status ? !problem && <div className="shimmer block" /> : <ul className="setup">
      <li><h2><Mark tone={docker === 'ready' ? 'good' : 'bad'} />Docker</h2><p>{docker === 'ready' ? 'Ready. Every test runs in a sealed box with no internet.' : docker === 'missing' ? <>Not installed. <a href="https://www.docker.com/products/docker-desktop/">Get Docker</a>, start it, then look again.</>
        : docker === 'off' ? 'Installed, but not running. Start it, then look again.' : 'Running, but the compiler isn’t downloaded. Stop the app in the terminal and start it again.'}</p>
        {docker !== 'ready' && <button className="side" type="button" onClick={again}>Look again</button>}</li>
      <li><h2><Mark tone={status.ai ? 'good' : 'plain'} />AI key</h2>{status.ai ? <p>Ready. {status.used} of {status.limit} calls used today.</p>
        : <><p>Optional. You can test your own fixes without it.</p><ol><li>Get a free key at <a href="https://build.nvidia.com/">build.nvidia.com</a>.</li><li>Copy <code>.env.example</code> to <code>.env</code>.</li><li>Put the key after <code>NVIDIA_API_KEY=</code>. Never paste it into this page.</li></ol><button className="side" type="button" onClick={again}>Look again</button></>}</li>
      <li><h2><Mark tone="good" />Your folder</h2><p>We only read and change <code>.c</code> files here:</p><pre tabIndex={0}>{status.folder}</pre><p>To use another one, start with <code>--folder</code> and its path.</p></li></ul>}</Page>
}
