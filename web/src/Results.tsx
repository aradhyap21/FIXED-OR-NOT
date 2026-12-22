import { useState } from 'react'
import { type Patch, type Results as Data, type Reviews, agreement, headline, nextTodo } from './data'
import { Dots } from './Dots'

export function Results({ data, reviews, restart }: { data: Data; reviews: Reviews; restart: () => void }) {
  const [all, setAll] = useState(false)
  const [sure, setSure] = useState(false)
  const total = data.patches.length
  const { reviewed, compared, agreed } = agreement(data.patches, reviews)
  const next = nextTodo(data.patches, reviews)
  const open = all || !next
  const shown = data.patches.filter(p => open || reviews[p.id])
  const by = (test: (p: Patch) => boolean) => shown.filter(test)
  const early = (p: Patch) => ['applies', 'builds', 'crash'].includes(p.stopped_at ?? '')
  const groups: [string, string, Patch[]][] = [
    ['Looked fixed, but wasn’t', 'The first crash was gone. Something else was still wrong.', by(p => !!p.stopped_at && !early(p))],
    ['Really fixed', 'Every try worked.', by(p => p.suggested.verdict === 'real')],
    ['Tricky', 'No crashes, but some answers were different.', by(p => p.suggested.verdict === 'unsure')],
    ['Never worked', 'It still crashed right away, or couldn’t run.', by(early)],
  ]
  return <main className="wrap results">
    <h1>{open ? headline(data.patches) : reviewed ? `You’ve checked ${reviewed} of ${total}` : 'You haven’t checked any yet'}</h1>
    <p className="big">{compared > 0 && `You matched the tests on ${agreed} of ${compared}. `}{!open ? 'Fixes show up here as you check them.' : data.source === 'sample' ? 'This is a practice set with mistakes put in on purpose. It says nothing about AI.' : 'These fixes were written by AI.'}</p>
    {data.stopped && <p className="bad">This run is not finished. {data.stopped}</p>}
    <p className="acts">{next && <a className="button" href={`#patch-${next.id}`}>{reviewed ? 'Keep going' : 'Start'}</a>}
      {next && <button className="link" onClick={() => setAll(!all)}>{all ? 'Hide the answers' : 'Show all the answers'}</button>}</p>
    {groups.map(([title, text, ps]) => ps.length > 0 && <section key={title}>
      <h2>{title} <span>{ps.length}</span></h2><p>{text}</p>
      <ul className="sheet">{ps.map(p => {
        const name = data.bugs.find(b => b.id === p.bug)?.name ?? p.bug, r = reviews[p.id]
        const you = !r ? 'Not checked yet' : `You said ${r.verdict === 'real' ? 'fixed' : 'not fixed'}`
        return <li key={p.id}><a href={`#patch-${p.id}`}>{p.outcomes ? <Dots marks={p.outcomes} cols={22} label="" /> : <span className="none">Can’t run</span>}<span>{name}<small>{you}</small></span></a></li>
      })}</ul>
    </section>)}
    {reviewed > 0 && <details className="more"><summary>More options</summary>
      <p>The practice programs are small and made for this app, so real software may give different results.</p>
      <p className="acts"><Export reviews={reviews} />
        {sure ? <button className="quiet" onClick={() => { restart(); setSure(false); setAll(false) }}>Yes, clear my {reviewed} answers</button> : <button className="quiet" onClick={() => setSure(true)}>Start over</button>}</p>
    </details>}
  </main>
}

function Export({ reviews }: { reviews: Reviews }) {
  const [state, setState] = useState<'' | 'copied' | 'blocked'>('')
  const text = JSON.stringify(reviews, null, 1)
  return <>
    <button className="quiet" onClick={() => navigator.clipboard.writeText(text).then(() => setState('copied'), () => setState('blocked'))}>{state === 'copied' ? 'Copied' : 'Copy my answers'}</button>
    {state === 'blocked' && <textarea readOnly rows={6} value={text} aria-label="Your answers, to copy by hand" onFocus={e => e.target.select()} />}
  </>
}
