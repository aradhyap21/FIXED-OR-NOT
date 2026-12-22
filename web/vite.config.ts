import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { viteSingleFile } from 'vite-plugin-singlefile'

// One self-contained HTML file: works on GitHub Pages, or opened straight from disk.
export default defineConfig({ base: './', plugins: [react(), viteSingleFile()] })
