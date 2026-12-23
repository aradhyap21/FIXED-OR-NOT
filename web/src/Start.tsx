import type { Patch, Results } from './data'
import { Dots, count, describe } from './Dots'

export function Start({ data, done, next }: { data: Results; done: number; next?: Patch }) {
  const good = data.patches.find(p => p.outcomes && !p.stopped_at && !p.differs)
  const bad = data.patches.filter(p => p.stopped_at === 'nearby' && p.outcomes && !p.outcomes.includes('d')).sort((a, b) => a.nearby_failed - b.nearby_failed)[0]
    ?? data.patches.find(p => p.stopped_at === 'nearby')
  const total = data.patches.length
  return <main className="start"><div className="wrap">
    <h1>Is it really fixed?</h1>
    <p className="big">A program crashed. Someone fixed it. We tried the fix about 260 more times, and every dot is one try.</p>
    <ul className="examples">
      {good && <li><Dots marks={good.outcomes!} cols={22} label={describe(good.outcomes!)} /><p><strong>Fixed</strong>Every try worked.</p></li>}
      {bad && <li><Dots marks={bad.outcomes!} cols={22} label={describe(bad.outcomes!)} /><p><strong>Not fixed</strong>The {count(bad.outcomes!, 'x')} pink dots still crashed.</p></li>}
    </ul>
    <p className="go">{next ? <a className="button light" href={`#patch-${next.id}`}>{done ? 'Keep going' : 'Start'}</a> : <a className="button light" href="#results">See my results</a>}
      <span>{done ? `${done} of ${total} done` : `${total} fixes to check. Stop whenever you like.`}</span></p>
    {data.source === 'sample' && <p className="note">This is a practice set. We wrote these fixes ourselves to test the app. An AI did not write them.</p>}
  </div></main>
}
