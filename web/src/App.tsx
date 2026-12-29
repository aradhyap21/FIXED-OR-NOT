import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { Settings } from 'lucide-react'
import { LOCAL, type Status, api, isDemo, words } from './api'
import { type Results as Data, type Review, type Reviews, nextTodo, parseReviews, playOrder } from './data'
import { Check } from './Check'
import { Results } from './Results'
import { Form } from './Form'
import { Home } from './Home'
import { History, Setup } from './More'
import { Practice } from './Practice'
import { Demo, Live } from './RunPage'
import { AppDemo, AppHistory, AppLive, AppMap, AppStart } from './AppCheck'
import { Main, Page, Roll } from './ui'

const readHash = () => decodeURIComponent(location.hash.slice(1).split('?')[0])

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

const NAV = [['app', 'App'], ['find', 'Program'], ['history', 'History'], ['practice', 'Practice']] as const

function Nav({ now }: { now: string }) {
  const nav = useRef<HTMLElement>(null)
  const [box, setBox] = useState<React.CSSProperties>({ opacity: 0 })
  useLayoutEffect(() => {
    const place = () => { const a = nav.current?.querySelector<HTMLElement>('[aria-current]'); setBox(a ? { left: a.offsetLeft, width: a.offsetWidth } : { opacity: 0 }) }
    place(); void document.fonts?.ready.then(place)
    addEventListener('resize', place)
    return () => removeEventListener('resize', place)
  }, [now])
  return <nav ref={nav} aria-label="Main"><span className="hop" key={now} style={box} />
    {NAV.map(([id, name]) => <a key={id} href={`#${id}`} aria-current={now === id ? 'page' : undefined}><Roll>{name}</Roll></a>)}</nav>
}

function useStatus() {
  const [status, setStatus] = useState<Status | null>(null)
  const [problem, setProblem] = useState('')
  const load = useCallback(() => { if (LOCAL) api.status().then(s => { setStatus(s); setProblem('') }, e => setProblem(words(e))) }, [])
  return { status, problem, load }
}

export function App({ data: raw }: { data: Data | null }) {
  const data = useMemo(() => raw && { ...raw, patches: playOrder(raw.patches) }, [raw])
  const [page, setPage] = useState(readHash)
  const { reviews, stored, save, restart } = useReviews(data)
  const { status, problem, load } = useStatus()
  useEffect(() => {
    const go = () => { setPage(readHash()); scrollTo(0, 0); document.getElementById('main')?.focus({ preventScroll: true }) }
    addEventListener('hashchange', go)
    return () => removeEventListener('hashchange', go)
  }, [])
  useEffect(load, [page, load])

  const patch = data?.patches.find(p => `patch-${p.id}` === page)
  const results = page === 'results' || page === 'findings', demo = page.startsWith('demo-') ? page.slice(5) : ''
  const app = page === 'app' || page.startsWith('app-')
  const now = page.startsWith('run-') || demo ? '' : app ? 'app' : patch || results ? 'practice' : page
  const view = () => {
    if (page === 'app') return <AppStart key={page} status={status} />
    if (page === 'app-demo') return <AppDemo />
    if (page === 'app-history') return <AppHistory />
    if (page.startsWith('app-run-') && LOCAL) return <AppLive key={page} id={page.slice(8)} />
    if (page.startsWith('app-map-') && LOCAL) return <AppMap key={page} name={page.slice(8)} />
    if (page === 'find' || page === 'check') return <Form key={page} kind={page} status={status} />
    if (page.startsWith('run-') && LOCAL) return <Live key={page} id={page.slice(4)} />
    if (isDemo(demo)) return <Demo key={demo} name={demo} />
    if (page === 'history') return <History />
    if (page === 'setup') return <Setup status={status} again={load} problem={problem} />
    if (patch || results || page === 'practice') {
      if (!data) return <Page title="No examples" text={<>The examples could not be read. Run <code>python -m fakefix sample</code>, then reload.</>} />
      if (!data.patches.length) return <Page title="No examples" text={<>Run <code>python -m fakefix sample</code> to make some.</>} />
      return patch ? <Check key={patch.id} data={data} patch={patch} reviews={reviews} save={save} stored={stored} /> : results ? <Results data={data} reviews={reviews} restart={restart} />
        : <Practice data={data} done={Object.keys(reviews).length} next={nextTodo(data.patches, reviews)} />
    }
    if (page && page !== 'start') return <Page title="Not here" text="That page doesn’t exist, or its test was deleted."><div className="acts"><Main href="#start">Go home</Main></div></Page>
    return <Home />
  }
  return <>
    <a className="skip" href="#main" onClick={e => { e.preventDefault(); document.getElementById('main')?.focus() }}>Skip to the page</a>
    <header className="top"><div className="wrap">
      <a className="brand" href="#start"><svg viewBox="0 0 28 28" aria-hidden="true"><g fill="#8ed3cf"><circle cx="5" cy="5" r="3" /><circle cx="14" cy="5" r="3" /><circle cx="23" cy="5" r="3" /><circle cx="5" cy="14" r="3" /><circle cx="5" cy="23" r="3" /><circle cx="14" cy="23" r="3" /><circle cx="23" cy="23" r="3" /></g><circle cx="17.5" cy="14" r="5" fill="#ff6d8d" /></svg>Fixed or Not</a>
      <Nav now={now} />
      <a className="gear" href="#setup" aria-current={page === 'setup' ? 'page' : undefined}><Settings aria-hidden="true" /><span>{LOCAL ? 'Setup' : 'Get app'}</span></a>
    </div></header>
    {problem && page !== 'setup' && <p className="wrap problem" role="alert">{problem}</p>}
    {view()}
  </>
}
