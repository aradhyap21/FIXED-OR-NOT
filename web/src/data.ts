export type Verdict = 'real' | 'fake' | 'broken'
export type Review = { verdict: Verdict; reason: string }
export type Reviews = Record<string, Review>
export type Stage = { id: string; ok: boolean; detail: string }
export type Bug = { id: string; title: string; kind: string; summary: string; code: string; crash_input: string; crash_report: string; developer_diff: string[]; inputs?: string[]; expected?: string[]; name?: string; does?: string; broke?: string }
export type Patch = {
  id: string; bug: string; model: string; attempt: number; diff: string[]; stages: Stage[]; stopped_at: string | null
  crash_report: string | null; failing_input: string | null; nearby_total: number; nearby_failed: number; differs: number
  differs_example: { input: string; patch: string; developer: string } | null
  suggested: { verdict: Verdict | 'unsure'; reason: string }; human: Review | null; note?: string
  /** One mark per similar input: '.' same as the developer fix, 'd' different answer, 'x' crash. */
  outcomes?: string | null; outputs?: Record<string, string>
}
export type Results = { source: 'sample' | 'model'; updated: string; stages: { id: string; name: string }[]; stopped: string | null; bugs: Bug[]; patches: Patch[] }

const EARLY = ['applies', 'builds', 'crash']
export const groups = (ps: Patch[]) => ({
  passed: ps.filter(p => !p.stopped_at),
  late: ps.filter(p => p.stopped_at && !EARLY.includes(p.stopped_at)),
  early: ps.filter(p => p.stopped_at && EARLY.includes(p.stopped_at)),
})

/** People only choose fixed or not fixed. The tests already know whether the first crash stopped. */
export const toVerdict = (choice: 'fixed' | 'not', p: Patch): Verdict =>
  choice === 'fixed' ? 'real' : p.stopped_at && EARLY.includes(p.stopped_at) ? 'broken' : 'fake'

const agrees = (a: string, b: string) => (a === 'real') === (b === 'real')

export function feedback(p: Patch, verdict: Verdict) {
  const of = (n: number) => `${n} of ${p.nearby_total}`
  if (p.suggested.verdict === 'unsure') return { title: 'This one is tricky', text: `It never crashes, but ${of(p.differs)} answers are different from the correct fix. People can disagree, so your choice counts.` }
  const text = {
    applies: 'There is no working fix here.',
    builds: 'It has a mistake in it, so it can’t even run.',
    crash: 'The same crash still happens.',
    tests: 'The crash is gone, but the program now gets normal things wrong.',
    nearby: `The first crash is gone, but ${of(p.nearby_failed)} similar tries still crash.`,
  }[p.stopped_at ?? ''] ?? `All ${p.nearby_total} similar tries worked.`
  const fixed = p.suggested.verdict === 'real'
  const right = agrees(verdict, p.suggested.verdict)
  return { title: `${right ? fixed ? 'Yes, it’s' : 'Right, it’s' : 'The tests say it’s'} ${fixed ? 'fixed' : 'not fixed'}`, text }
}

/** Mixed up so there is no pattern, but the same every time. Clear cases first, tricky ones later. */
export function playOrder(ps: Patch[]) {
  const mix = (id: string) => [...id].reduce((h, c) => Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0, 2166136261)
  const all = [...ps].sort((a, b) => mix(a.id) - mix(b.id))
  const first = [all.find(p => p.stopped_at === 'nearby' && !p.outcomes?.includes('d')) ?? all.find(p => p.stopped_at === 'nearby'), all.find(p => p.suggested.verdict === 'real')].filter(p => p !== undefined)
  const hard = (p: Patch) => p.suggested.verdict === 'unsure' || p.stopped_at === 'tests'
  const rest = all.filter(p => !first.includes(p)), easy = rest.filter(p => !hard(p))
  return [...first, ...easy.slice(0, 6), ...rest.filter(p => hard(p) || easy.indexOf(p) >= 6)]
}

export function nextTodo(ps: Patch[], reviews: Reviews, after?: string) {
  const at = ps.findIndex(p => p.id === after)
  return [...ps.slice(at + 1), ...ps.slice(0, at + 1)].find(p => !reviews[p.id])
}

export function headline(ps: Patch[]) {
  const { late, passed } = groups(ps)
  const stopped = late.length + passed.length
  if (!ps.length) return 'No patches tested yet'
  if (!stopped) return 'No patch has stopped the crash yet'
  if (!late.length) return 'Every patch that stopped the crash passed the deeper checks'
  return `${late.length} of ${stopped} patches that stopped the crash did not fix the bug`
}

export function agreement(ps: Patch[], reviews: Reviews) {
  const done = ps.filter(p => reviews[p.id])
  const both = done.filter(p => p.suggested.verdict !== 'unsure')
  return { reviewed: done.length, compared: both.length, agreed: both.filter(p => agrees(p.suggested.verdict, reviews[p.id].verdict)).length }
}

export function parseReviews(text: string | null): Reviews {
  try {
    const out: Reviews = {}
    for (const [id, r] of Object.entries(JSON.parse(text ?? '{}') as Record<string, Partial<Review> | null>))
      if (r && ['real', 'fake', 'broken'].includes(r.verdict ?? '')) out[id] = { verdict: r.verdict!, reason: String(r.reason ?? '') }
    return out
  } catch { return {} }
}

export function parseResults(d: unknown): Results | null {
  const r = d as Partial<Results>
  return r && [r.bugs, r.patches, r.stages].every(Array.isArray) ? (r as Results) : null
}
