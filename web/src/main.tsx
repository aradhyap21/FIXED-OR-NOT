import '@fontsource-variable/figtree/wght.css'
import '@fontsource/jetbrains-mono/latin-400.css'
import './style.css'
import { createRoot } from 'react-dom/client'
import { App } from './App'
import { parseResults } from './data'
import raw from './results.json'

createRoot(document.getElementById('root')!).render(<App data={parseResults(raw)} />)
