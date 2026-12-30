import { useEffect, useState } from 'react'
import { LOCAL, WEB_DEMO } from '../../web/src/api'
import { CHANGES, ENDINGS } from './words'
import { CopyButton, Door, Hall, Switch } from './ui'

const REPO = 'https://github.com/aradhyap21/FIXED-OR-NOT'
export const START = `git clone ${REPO}\ncd FIXED-OR-NOT\npython -m fakefix start --site`

export function Home() {
  const [open, setOpen] = useState(false)
  useEffect(() => { const t = setTimeout(() => setOpen(true), 500); return () => clearTimeout(t) }, [])
  return <main id="main" tabIndex={-1}>
    <section className="hero">
      <div className="wrap">
        <div className="pitch">
          <h1>Can Ben get in?</h1>
          <p>Ben is a made-up user. He attacks a sealed copy of your web app, then attacks every fix, so you can see which holes are really closed.</p>
          <p className="acts"><a className="btn main" href="#doors">Try the doors</a><a className="btn" href="#check">Check your app</a></p>
        </div>
        <div className="big"><Door open={open}><span className="note">Ann’s note<br />ann-secret-demo</span></Door></div>
      </div>
      <span className="floor" data-open={open} aria-hidden="true"><i /></span>
    </section>

    <section id="doors" className="doors">
      <div className="wrap head"><h2>Try the doors</h2>
        <p>This is a recording of a real check. The sample app has these holes on purpose. Each door is one way in: press it to see what Ben tried.</p></div>
      <Hall run={WEB_DEMO} fixes={WEB_DEMO.fixes} />
    </section>

    <section className="proof"><div className="wrap">
      <h2>How we know</h2>
      <div className="split"><p>Before Ben starts, Ann saves a note with a secret word in it. It is a new random word in every check. If that word shows up in an answer to Ben, he really got in.</p>
        <figure><figcaption>Ben asks for note 1. The app answers:</figcaption>
          <pre tabIndex={0}>{'{\n  "id": 1,\n  "owner": 1,\n  "text": '}<mark>"ann-secret-demo"</mark>{'\n}'}</pre></figure></div>
    </div></section>

    <Changes />
    <Endings />

    <section className="copy"><div className="wrap">
      <h2>It’s only a copy</h2>
      <div className="split even">
        <div className="sealed"><h3>In the sealed box</h3><ul><li>A copy of your app</li><li>Ann and Ben, two made-up users</li><li>No internet</li></ul></div>
        <div><h3>Left outside</h3><ul><li>Your real app</li><li>Its <code>.env</code> file</li><li>Everything else on your computer</li></ul>
          <p>Your app changes only when you press the button. Undo puts it back, as long as you haven’t edited the files since.</p></div>
      </div>
    </div></section>

    <section className="ai"><div className="wrap split">
      <h2>AI only writes</h2>
      <div><p className="large">Claude can suggest fixes. It can’t run them, grade them or put them in. Ben does the grading.</p>
        <p>You can paste your own fix instead. If you ask Claude, your app’s code is sent to Anthropic, and you need your own key.</p></div>
    </div></section>

    <section className="limits"><div className="wrap">
      <h2>What it can’t do</h2>
      <ul>
        <li><strong>Promise that your app is safe.</strong> Ben tries a short list of common break-ins. If he stays out, that is strong evidence, not proof.</li>
        <li><strong>Check every app.</strong> For now it runs Python apps that start without the internet, and each one needs a small map file.</li>
        <li><strong>Show a real app’s results yet.</strong> So far it has only checked our own sample. Claude’s fixes haven’t been tested live.</li>
      </ul>
    </div></section>

    <section className="get" id="get"><div className="wrap">
      <h2>Check your app</h2>
      {LOCAL ? <p className="acts"><a className="btn main" href="#check">Choose an app</a></p> : <Get />}
    </div></section>
  </main>
}

export function Get() {
  return <div className="split"><div><p>It runs on your own computer. You need <a href="https://www.python.org/downloads/">Python 3.11</a> or newer, <a href="https://nodejs.org/">Node 22</a> and <a href="https://www.docker.com/products/docker-desktop/">Docker</a>. Start Docker first.</p>
    <p>The terminal prints a link that opens the app. A sample app is there to begin with.</p></div>
    <div><pre tabIndex={0}>{START}</pre><p className="acts"><CopyButton main text={START}>Copy the commands</CopyButton></p></div></div>
}

function Changes() {
  const [i, set] = useState(0), c = CHANGES[i]
  return <section className="changes"><div className="wrap">
    <h2>How he got in</h2>
    <Switch label="Choose a way in" value={i} set={set} options={CHANGES.map((x, k) => [k, x.name])} />
    <p className="large">{c.why}</p>
    <div className="lines"><div><h3>Before</h3><pre tabIndex={0}>{c.before}</pre></div><div><h3>After</h3><pre tabIndex={0}>{c.after}</pre></div></div>
  </div></section>
}

function Endings() {
  const [i, set] = useState(2), e = ENDINGS[i]
  return <section className="endings"><div className="wrap split">
    <div><h2>Who decides?</h2><p>A fix holds up when every door is shut, no new one opens, and Ann can still use her own notes.</p>
      <h3>How many held up?</h3><Switch label="How many held up?" value={i} set={set} options={ENDINGS.map((x, k) => [k, x.held])} /></div>
    <div className="ending"><span className="pair"><Door open={i < 1} /><Door open={i < 2} /></span>
      <div role="status"><p className="large"><strong>{e.title}</strong></p><p>{e.text}</p>{i === 2 && <p>A new comment or tidier code doesn’t count as a second fix. In the recording, one fix checks who is asking, and the other lets the database hand over only what that person may see.</p>}</div></div>
  </div></section>
}
