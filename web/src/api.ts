import demos from './demos.json'
import webdemos from './webdemos.json'

export type Result = 'held' | 'changed' | 'crashed' | 'broken'
export type Source = 'ai' | 'you' | 'practice'
export type Fix = {
  n: number; source: Source; state: 'waiting' | 'asking' | 'testing' | 'done'; code: string | null; diff: string[]; result: Result | null; detail: string
  /** One mark per try: '.' worked, 'd' different answer, 'x' crashed. */
  marks: string | null; answers: Record<string, string | null>; crash_answer: string | null; report: string | null
  size: number; crashed: number; changed: number; example: { typed: string; before: string | null; after: string | null } | null
}
export type Decision = {
  kind: 'apply' | 'ask' | 'none'; why: 'one' | 'disagree' | 'unstable' | null; pick: number | null; groups: number[][]
  split: { typed: string; answers: { fix: number; says: string }[] } | null
}
export type Run = {
  id: string; kind: 'find' | 'check'; created: string; state: 'working' | 'done' | 'failed' | 'stopped'; step: 'original' | 'fixes'
  error: { field: string; text: string } | null; file: string | null; code: string; crash: string; works: string | null; auto: boolean
  practice: string | null; model: string | null; tries: string[]; old: (string | null)[]; unstable: number[]; crash_report: string | null
  works_answer: string | null; fixes: Fix[]; decision: Decision | null; applied: { fix: number; by: 'you' | 'auto'; at: string; undone: boolean } | null
}
export type Row = { id: string; kind: 'find' | 'check'; created: string; state: Run['state']; file: string | null; crash: string; fixes: number; held: number; decision: Decision['kind'] | null; applied: boolean }
export type Status = { docker: 'ready' | 'off' | 'missing' | 'no-image'; ai: boolean; ai_problem: string | null; used: number; limit: number; model: string; maker: string; folder: string; files: string[]; apps_folder: string; apps: AppRow[] }

// The web-app security check
export type FindingState = 'open' | 'safe' | 'skipped' | 'error'
/** Said wherever a result could be read as "all good" although some break-ins couldn't be tried. */
export const untried = (n: number) => n ? ` ${n} break-in${n === 1 ? '' : 's'} couldn’t be tried, so this says nothing about ${n === 1 ? 'it' : 'them'}.` : ''
export type Finding = { id: string; title: string; kind: string; severity: string; state: FindingState; detail: string; request: string; response: string }
export type WebResult = 'held' | 'open' | 'broke-more' | 'broke-app' | 'cant-run'
export type WebFix = {
  n: number; source: 'ai' | 'you' | 'example'; state: 'waiting' | 'asking' | 'testing' | 'done'; result: WebResult | null
  detail: string; closed: string[]; still: string[]; opened: string[]; findings?: Finding[]; diff: string[]; size: number; files: string[]; changes: Record<string, string>
}
export type WebDecision = { kind: 'apply' | 'ask' | 'none' | 'scan'; why: 'one' | null; pick: number | null; groups: number[][] }
export type Baseline = { ok: boolean; error: string | null; findings: Finding[]; open: string[]; app_log: string }
export type WebRun = {
  id: string; created: string; state: 'working' | 'done' | 'failed' | 'stopped'; step: 'attacking' | 'fixing'
  error: { field: string; text: string } | null; app: string | null; example: boolean; model: string | null; auto: boolean
  baseline: Baseline | null; fixes: WebFix[]; decision: WebDecision | null; applied: { fix: number; by: 'you' | 'auto'; at: string; undone: boolean } | null
}
export type WebRow = { id: string; app: string | null; created: string; state: WebRun['state']; open: number; skipped?: number; held: number; decision: WebDecision['kind'] | null; applied: boolean }
export type AppRow = { name: string; mapped: boolean; runtime: string }
export type NewWeb = { app: string | null; source: 'scan' | 'ai' | 'you' | 'example'; fix?: string; ai?: number; auto?: boolean }
export type NewRun = { kind: 'find' | 'check'; file: string | null; code: string; crash: string; works: string | null; fix?: string; ai?: number; practice?: DemoName; auto?: boolean; after?: string }

export type DemoName = 'agree' | 'disagree' | 'none'
export const DEMOS = demos as unknown as Record<DemoName, Run>
export const DEMO_LIST: { name: DemoName; title: string; text: string }[] = [
  { name: 'agree', title: 'Two fixes agree', text: 'It can choose for you.' },
  { name: 'disagree', title: 'Two fixes disagree', text: 'Only you know which is right.' },
  { name: 'none', title: 'Every fix fails', text: 'Your file is left alone.' },
]
export const isDemo = (name: string): name is DemoName => name in DEMOS

export const WEB_DEMO = (webdemos as unknown as Record<string, WebRun>).notes

/** The public site can't run code, so it replays recorded tests. The same page on your own computer runs real ones. */
export const LOCAL = typeof location !== 'undefined' && location.protocol === 'http:' && ['127.0.0.1', 'localhost'].includes(location.hostname)

export class ApiError extends Error {
  status: number; field: string | null
  constructor(status: number, text: string, field: string | null) { super(text); this.status = status; this.field = field }
}

async function ask<T>(method: string, path: string, body?: unknown): Promise<T> {
  let r: Response
  try {
    r = await fetch(`/api/${path}`, { method, credentials: 'same-origin', headers: method === 'GET' ? {} : { 'X-Fixed-Or-Not': '1', 'Content-Type': 'application/json' }, body: method === 'POST' ? JSON.stringify(body ?? {}) : undefined })
  } catch { throw new ApiError(0, 'The app isn’t running. Start it again in your terminal.', null) }
  const data = await r.json().catch(() => null) as { error?: string; field?: string } | null
  if (!r.ok) throw new ApiError(r.status, data?.error ?? 'Something went wrong. Try again.', data?.field ?? null)
  return data as T
}

const at = (id: string) => `runs/${encodeURIComponent(id)}`
export const api = {
  status: () => ask<Status>('GET', 'status'),
  file: (name: string) => ask<{ name: string; code: string }>('GET', `files/${encodeURIComponent(name)}`),
  runs: () => ask<{ runs: Row[] }>('GET', 'runs').then(r => r.runs),
  run: (id: string) => ask<Run>('GET', at(id)),
  start: (body: NewRun) => ask<Run>('POST', 'runs', body),
  stop: (id: string) => ask<Run>('POST', `${at(id)}/stop`),
  apply: (id: string, fix: number) => ask<Run>('POST', `${at(id)}/apply`, { fix }),
  undo: (id: string) => ask<Run>('POST', `${at(id)}/undo`),
  remove: (id: string) => ask<unknown>('DELETE', at(id)),
  apps: () => ask<{ apps: AppRow[] }>('GET', 'apps').then(r => r.apps),
  mapPrompt: (name: string) => ask<{ prompt: string }>('GET', `apps/${encodeURIComponent(name)}/map-prompt`).then(r => r.prompt),
  webruns: () => ask<{ runs: WebRow[] }>('GET', 'webruns').then(r => r.runs),
  webrun: (id: string) => ask<WebRun>('GET', `webruns/${encodeURIComponent(id)}`),
  startWeb: (body: NewWeb) => ask<WebRun>('POST', 'webruns', body),
  stopWeb: (id: string) => ask<WebRun>('POST', `webruns/${encodeURIComponent(id)}/stop`),
  applyWeb: (id: string, fix: number) => ask<WebRun>('POST', `webruns/${encodeURIComponent(id)}/apply`, { fix }),
  undoWeb: (id: string) => ask<WebRun>('POST', `webruns/${encodeURIComponent(id)}/undo`),
  removeWeb: (id: string) => ask<unknown>('DELETE', `webruns/${encodeURIComponent(id)}`),
}
export const words = (e: unknown) => e instanceof Error ? e.message : 'Something went wrong. Try again.'
