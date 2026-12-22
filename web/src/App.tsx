import { useEffect, useMemo, useState } from 'react'
import { type Results as Data, type Review, type Reviews, nextTodo, parseReviews, playOrder } from './data'
import { Check } from './Check'
import { Results } from './Results'
import { Start } from './Start'

const readHash = () => decodeURIComponent(location.hash.slice(1))

function useReviews(data: Data | null) {
  const key = `ffd-reviews-${data?.source}`
  const [local, setLocal] = useState<Reviews>(() => { try { return parseReviews(localStorage.getItem(key)) } catch { return {} } })
  const [stored, setStored] = useState(true)
  const reviews = useMemo(() => {
    const all: Reviews = {}
    for (const p of data?.patches ?? []) {
      const r = local[p.id] ?? p.human
      if (r) all[p.id] = r
    }
    return all
  }, [data, local])
  const write = (next: Reviews) => {
    setLocal(next)
    try { localStorage.setItem(key, JSON.stringify(next)); setStored(true) } catch { setStored(false) }
  }
  return { reviews, stored, save: (id: string, r: Review) => write({ ...local, [id]: r }), restart: () => write({}) }
}

export function App({ data: raw }: { data: Data | null }) {
  const data = useMemo(() => raw && { ...raw, patches: playOrder(raw.patches) }, [raw])
  const [page, setPage] = useState(readHash)
  const { reviews, stored, save, restart } = useReviews(data)
  useEffect(() => {
    const go = () => { setPage(readHash()); scrollTo(0, 0) }
    addEventListener('hashchange', go)
    return () => removeEventListener('hashchange', go)
  }, [])

  if (!data) return <main className="wrap plain-page"><h1>The results file could not be read</h1><p>Run <code>python -m fakefix sample</code> to make a new one, then reload this page.</p></main>
  if (!data.patches.length) return <main className="wrap plain-page"><h1>Nothing to check yet</h1><p>Run <code>python -m fakefix run --model kimi-k3.1-pro</code> to ask an AI for fixes.</p></main>

  const patch = data.patches.find(p => `patch-${p.id}` === page)
  const results = page === 'results' || page === 'findings'
  const todo = nextTodo(data.patches, reviews)
  return <>
    <header><div className="wrap">
      <a className="brand" href="#start"><svg viewBox="0 0 28 28" aria-hidden="true"><g fill="#8ed3cf"><circle cx="5" cy="5" r="3" /><circle cx="14" cy="5" r="3" /><circle cx="23" cy="5" r="3" /><circle cx="5" cy="14" r="3" /><circle cx="5" cy="23" r="3" /><circle cx="14" cy="23" r="3" /><circle cx="23" cy="23" r="3" /></g><circle cx="17.5" cy="14" r="5" fill="#ff6d8d" /></svg>Fixed or Not</a>
      <a className="tab" href="#results" aria-current={results ? 'page' : undefined}>My results</a>
    </div></header>
    {patch ? <Check key={patch.id} data={data} patch={patch} reviews={reviews} save={save} stored={stored} />
      : results ? <Results data={data} reviews={reviews} restart={restart} />
      : <Start data={data} done={Object.keys(reviews).length} next={todo} />}
  </>
}
