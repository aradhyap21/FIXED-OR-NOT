import type { Patch, Results } from './data'
import { Dots, count, describe } from './Dots'
import { Main, Mark, Page } from './ui'

export function Practice({ data, done, next }: { data: Results; done: number; next?: Patch }) {
  const good = data.patches.find(p => p.outcomes && !p.stopped_at && !p.differs)
  const bad = data.patches.filter(p => p.stopped_at === 'nearby' && p.outcomes && !p.outcomes.includes('d')).sort((a, b) => a.nearby_failed - b.nearby_failed)[0]
    ?? data.patches.find(p => p.stopped_at === 'nearby')
  const total = data.patches.length
  return <Page title="Practice" text="Programs crashed and someone fixed them. Can you tell which fixes really work? Every dot is one try.">
    <div className="acts">{next ? <Main href={`#patch-${next.id}`}>{done ? 'Keep going' : 'Start'}</Main> : null}<a className="side" href="#results">My results</a></div>
    <p className="foot">{done ? `${done} of ${total} done.` : `${total} fixes. Stop whenever you like.`}</p>
    <ul className="grid two">
      {good && <li className="card"><h2><Mark tone="good" />Fixed</h2><Dots marks={good.outcomes!} label={describe(good.outcomes!)} /><p>Every try worked.</p></li>}
      {bad && <li className="card"><h2><Mark tone="bad" />Not fixed</h2><Dots marks={bad.outcomes!} label={describe(bad.outcomes!)} /><p>The {count(bad.outcomes!, 'x')} pink dots still crashed.</p></li>}
    </ul>
    {data.source === 'sample' && <p className="foot">We wrote these fixes ourselves. An AI did not write them.</p>}
  </Page>
}
