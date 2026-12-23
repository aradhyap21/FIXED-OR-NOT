import { DEMOS, DEMO_LIST } from './api'
import { Dots, describe } from './Dots'
import { Main, Mark, Tilt } from './ui'

const { fixes } = DEMOS.agree
const SHOWN = [fixes[0], fixes[1], fixes[3]]

export function Home() {
  return <main id="main" tabIndex={-1}>
    <section className="hero"><div className="wrap">
      <div className="pitch">
        <h1>Is it really fixed?</h1>
        <p className="lead">Your C program crashes. We test several fixes on copies, then show you which one works. Your file stays safe.</p>
        <div className="acts"><Main href="#find">Fix a program</Main><a className="side" href="#demo-agree">See it work</a></div>
      </div>
      <ul className="trio" aria-label="Three fixes for one crash, tested the same way">
        {SHOWN.map((f, i) => <li key={f.n} style={{ '--i': i } as React.CSSProperties}><Dots marks={f.marks!} label={describe(f.marks!)} />
          <p><Mark tone={f.result === 'held' ? 'good' : f.result === 'changed' ? 'ask' : 'bad'} />{f.result === 'held' ? 'This one works' : f.result === 'changed' ? 'New wrong answers' : 'One try crashed'}</p></li>)}
      </ul>
    </div></section>
    <section className="wrap band"><h2>How it works</h2>
      <ol className="steps">
        <li><h3>Copy</h3><p>Each fix gets its own copy, locked away from the internet and your files.</p></li>
        <li><h3>Try</h3><p>We type about 260 things into each copy and watch. Every dot is one try.</p></li>
        <li><h3>Choose</h3><p>If fixes agree, take the smallest. If they don’t, you decide.</p></li>
      </ol></section>
    <section className="wrap band"><h2>Three endings</h2>
      <div className="grid three">{DEMO_LIST.map(d => <Tilt key={d.name} href={`#demo-${d.name}`}><h3>{d.title}</h3><p>{d.text}</p></Tilt>)}</div></section>
    <section className="wrap band"><h2>Got a fix already?</h2><p className="lead">Paste it next to the old program and see if it holds up. Or practice spotting bad fixes first.</p>
      <div className="acts"><a className="side" href="#check">Check a fix</a><a className="side" href="#practice">Practice</a></div></section>
  </main>
}
