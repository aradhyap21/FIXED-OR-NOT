import { useCallback, useEffect, useState } from 'react'
import { LOCAL, type Status, api, words } from '../../web/src/api'
import { Home } from './Home'
import { History, Live, MapApp, Page, Recording, Start } from './Tool'

const HOME = ['', 'about', 'doors', 'get', 'main']
const read = () => { try { return decodeURIComponent(location.hash.slice(1)) } catch { return 'lost' } }

export function App() {
  const [at, setAt] = useState(read)
  const [status, setStatus] = useState<Status | null>(null)
  const [problem, setProblem] = useState('')
  const load = useCallback(() => { if (LOCAL) api.status().then(s => { setStatus(s); setProblem('') }, e => setProblem(words(e))) }, [])
  // On your own computer you came to use the app, so it opens on the check.
  const page = !at && LOCAL ? 'check' : at, home = HOME.includes(page)
  useEffect(() => { const go = () => setAt(read()); addEventListener('hashchange', go); return () => removeEventListener('hashchange', go) }, [])
  useEffect(() => {
    if (!at) return
    const target = home ? document.getElementById(at) : null
    if (target) target.scrollIntoView(); else scrollTo(0, 0)
    document.getElementById('main')?.focus({ preventScroll: true })
  }, [at, home])
  useEffect(() => { load(); addEventListener('focus', load); return () => removeEventListener('focus', load) }, [page, load])
  const view = () => {
    if (home) return <Home />
    if (page === 'check') return <Start status={status} problem={problem} />
    if (page === 'recording') return <Recording />
    if (page === 'history') return <History />
    if (LOCAL && page.startsWith('run-')) return <Live key={page} id={page.slice(4)} />
    if (LOCAL && page.startsWith('map-')) return <MapApp key={page} name={page.slice(4)} />
    return <Page title="Not here" text="That page doesn’t exist, or its check was deleted."><p className="wrap acts"><a className="btn main" href="#about">Go home</a></p></Page>
  }
  const link = (id: string, name: string) => <a href={`#${id}`} aria-current={page === id ? 'page' : undefined}>{name}</a>
  return <div className={home ? 'home' : 'tool'}>
    <a className="skip" href="#main" onClick={e => { e.preventDefault(); document.getElementById('main')?.focus() }}>Skip to the page</a>
    <header className="top"><nav className="wrap" aria-label="Main"><a className="brand" href="#about">Fixed or Not</a>{link('recording', 'Example')}{LOCAL && link('history', 'Past checks')}{link('check', 'Check')}</nav></header>
    {view()}
    <footer><div className="wrap"><p>Fixed or Not is a prototype by Aradhya. Passing a check is strong evidence, not proof.</p>
      <p><a href="https://aradhyap21.github.io/FIXED-OR-NOT/#practice">Practice game</a><a href="https://github.com/aradhyap21/FIXED-OR-NOT">Code</a><a href="https://github.com/aradhyap21/FIXED-OR-NOT/blob/main/SECURITY.md">Security</a></p></div></footer>
  </div>
}
