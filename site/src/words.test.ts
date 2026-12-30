import { expect, test } from 'vitest'
import sample from '../../fakefix/web/samples/notes/app.py?raw'
import fixed from '../../fakefix/web/samples/notes/fixes/fixed.py?raw'
import { WEB_DEMO, type WebFix, type WebRun } from '../../web/src/api'
import { CHANGES, doors, openCount, rowLabel, story } from './words'

const [first] = WEB_DEMO.fixes
const run = (x: Partial<WebRun>): WebRun => ({ ...WEB_DEMO, ...x })
const fix = (x: Partial<WebFix>): WebFix => ({ ...first, ...x })

test('the recorded check has eleven doors, ten open, and none open after the fix', () => {
  expect(doors(WEB_DEMO, null)).toHaveLength(11)
  expect(openCount(doors(WEB_DEMO, null))).toBe(10)
  expect(openCount(doors(WEB_DEMO, first))).toBe(0)
  expect(doors(WEB_DEMO, first).every(d => d.state === 'safe')).toBe(true)
})

test('a hole the fix left open stays open, even when the engine did not list it again', () => {
  const left = doors(WEB_DEMO, fix({ closed: [], still: ['keys-in-code'], findings: [] }))
  expect(left.find(d => d.id === 'keys-in-code')?.state).toBe('open')
  expect(left.find(d => d.id === 'idor-read')?.state).toBe('skipped')
})

test('a way in that the fix opened gets its own door', () => {
  const extra = { ...WEB_DEMO.baseline!.findings[0], id: 'new', state: 'open' as const }
  const all = doors(WEB_DEMO, fix({ findings: [...first.findings!, extra] }))
  expect(all).toHaveLength(12)
  expect(openCount(all)).toBe(1)
})

test('every ending says something true and never says proven or safe', () => {
  const kinds = (['apply', 'ask', 'none', 'scan'] as const).map(kind => story(run({ decision: { kind, why: null, pick: 1, groups: [] } })))
  const others = [run({ state: 'working' }), run({ state: 'stopped' }), run({ state: 'failed' }), run({ applied: { fix: 1, by: 'you', at: '', undone: false } }), run({ applied: { fix: 1, by: 'you', at: '', undone: true } })].map(story)
  for (const s of [...kinds, ...others]) { expect(s.title.length).toBeLessThanOrEqual(17); expect(`${s.title} ${s.text}`).not.toMatch(/proven|is safe/i) }
  expect(new Set([...kinds, ...others].map(s => s.title)).size).toBe(9)
})

test('a break-in that could not be tried is never told as kept out', () => {
  const findings = [{ ...WEB_DEMO.baseline!.findings[0], state: 'skipped' as const }]
  const s = story(run({ baseline: { ...WEB_DEMO.baseline!, open: [], findings }, decision: { kind: 'scan', why: null, pick: null, groups: [] } }))
  expect(s.title).toBe('Not all tried')
  expect(s.text).toContain('1 break-in couldn’t be tried')
  expect(rowLabel({ id: 'a', app: 'a', created: '', state: 'done', open: 0, skipped: 1, held: 0, decision: 'scan', applied: false })).toBe('Not all tried')
})

test('the code shown on the page is really in the sample and in the fix', () => {
  const flat = (s: string) => s.replace(/\s+#.*$/gm, '').replace(/\s+/g, '')
  for (const c of CHANGES) { expect(flat(sample)).toContain(flat(c.before)); expect(flat(fixed)).toContain(flat(c.after)) }
})
