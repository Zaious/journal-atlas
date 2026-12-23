import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import { renderGlossary } from './src/glossary.ts'

const REFERENCES = join(dirname(fileURLToPath(import.meta.url)), '../../skills/journal-atlas/references')
const FILES = { en: join(REFERENCES, 'glossary.md'), 'zh-Hant': join(REFERENCES, 'glossary.zh-Hant.md') }

/**
 * `virtual:glossary`: the repository's glossary rendered to HTML (see
 * src/glossary.ts) for the server build, and `null` for the browser build,
 * which keeps the prerendered markup instead of shipping it twice.
 */
function glossary(): Plugin {
  const ID = 'virtual:glossary'
  return {
    name: 'glossary',
    resolveId: (id) => (id === ID ? `\0${ID}` : undefined),
    load(id, options) {
      if (id !== `\0${ID}`) return
      if (!options?.ssr) return 'export const GLOSSARY = null;'
      for (const f of Object.values(FILES)) this.addWatchFile(f)
      const en = readFileSync(FILES.en, 'utf8')
      const zh = readFileSync(FILES['zh-Hant'], 'utf8')
      const pages = { en: renderGlossary(en, en, 'en'), 'zh-Hant': renderGlossary(zh, en, 'zh-Hant') }
      return `export const GLOSSARY = ${JSON.stringify(pages)};`
    },
  }
}

/**
 * public/calls.js is served as /assets/calls-<hash of its content>.js
 * (prerender.js moves it there). The hash is in the file name and not in a
 * query: while a deploy spreads, a server that is still on the last one answers
 * `calls.js?v=<new>` with the old script, and the cache keeps that for hours.
 * It has no file of the new name, so it can only say 404, which is not stored.
 * public/journals-filter.js is served the same way.
 */
const hashed = (file: string, name: string) => {
  const script = readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'public', file))
  return `/assets/${name}-${createHash('sha256').update(script).digest('hex').slice(0, 10)}.js`
}
const CALLS_SCRIPT = hashed('calls.js', 'calls')
const INDEX_SCRIPT = hashed('journals-filter.js', 'journals-filter')

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), glossary()],
  define: { __CALLS_SCRIPT__: JSON.stringify(CALLS_SCRIPT), __INDEX_SCRIPT__: JSON.stringify(INDEX_SCRIPT) },
})
