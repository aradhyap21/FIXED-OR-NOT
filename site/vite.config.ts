import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import react from '@vitejs/plugin-react'
import { type Plugin, defineConfig } from 'vite'
import { viteSingleFile } from 'vite-plugin-singlefile'

// The same lock as web/vite.config.ts. Change both together.
/** Lets only the scripts and styles we built run, on hosts where we can't set headers. The local server sends the same rule as a header. */
const lockPage = (): Plugin => ({
  name: 'lock-page', apply: 'build', closeBundle() {
    const file = new URL('dist/index.html', import.meta.url), html = readFileSync(file, 'utf8')
    const hashes = (tag: string) => [...html.matchAll(new RegExp(`<${tag}\\b[^>]*>([\\s\\S]*?)</${tag}>`, 'g'))].map(m => `'sha256-${createHash('sha256').update(m[1]).digest('base64')}'`).join(' ')
    const policy = `default-src 'none'; script-src ${hashes('script')}; style-src ${hashes('style')}; img-src data:; font-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'`
    writeFileSync(file, html.replace('<meta charset="utf-8">', () => `<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="${policy}">`))
  },
})

// One self-contained HTML file: works on GitHub Pages, or opened straight from disk.
export default defineConfig({ base: './', server: { fs: { allow: ['..'] } }, plugins: [react(), viteSingleFile(), lockPage()] })
