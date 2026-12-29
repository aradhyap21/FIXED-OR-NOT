import { ShieldCheck } from 'lucide-react'
import { WEB_DEMO } from './api'
import { Main, Mark } from './ui'

const SHOWN = (WEB_DEMO.baseline?.findings.filter(f => f.state === 'open') ?? []).slice(0, 3)

export function Home() {
  return <main id="main" tabIndex={-1}>
    <section className="hero"><div className="wrap">
      <div className="pitch">
        <h1>Is your app safe?</h1>
        <p className="lead">Built your app fast, or with AI? We try to break into a sealed copy, prove what gets in, then test fixes one by one and put in only the one that holds. Your real app stays untouched.</p>
        <div className="acts"><Main href="#app-demo">See it work</Main><a className="side" href="#app">Check my app</a></div>
      </div>
      <ul className="trio" aria-label="Three ways a sample app was broken into">
        {SHOWN.map((f, i) => <li key={f.id} style={{ '--i': i } as React.CSSProperties}>
          <p className="verdict"><Mark tone="bad" /><strong>{f.title}</strong></p>
          <p className="line">{f.detail}</p></li>)}
      </ul>
    </div></section>
    <section className="wrap band"><h2>How it works</h2>
      <ol className="steps">
        <li><h3>Break in</h3><p>Two made-up users try the common ways in on a sealed copy of your app, with no internet. A secret marker proves what really got through.</p></li>
        <li><h3>Try fixes</h3><p>Each fix gets its own fresh copy. We run every break-in again and see if it closes the holes without breaking anything else.</p></li>
        <li><h3>Choose</h3><p>If two fixes agree, we can put in the smallest one for you. If only one works, you read it and decide. Nothing holds up, nothing changes.</p></li>
      </ol></section>
    <section className="wrap band"><h2>What it looks for</h2>
      <p className="lead">The holes that hit fast-built and AI-built apps most: one user reading another’s data, logins that let anyone in, admin pages left open, secrets in the code, and more.</p>
      <div className="acts"><a className="side" href="#app-demo"><span><ShieldCheck aria-hidden="true" /> Watch a real check</span></a></div></section>
    <section className="wrap band"><h2>Prefer a small example first?</h2><p className="lead">Fixed or Not started by testing fixes for a crashing C program. Same idea, smaller: try several fixes on copies, keep the one that holds.</p>
      <div className="acts"><a className="side" href="#find">Fix a program</a><a className="side" href="#demo-agree">See that demo</a></div></section>
  </main>
}
