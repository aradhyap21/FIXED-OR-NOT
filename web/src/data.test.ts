import { expect, test } from 'vitest'
import { agreement, feedback, groups, headline, nextTodo, parseResults, parseReviews, playOrder, toVerdict, type Patch, type Results } from './data'

const patch = (id: string, at: string | null, verdict = 'real'): Patch => ({
  id, bug: 'b', model: 'm', attempt: 1, diff: [], stages: [], stopped_at: at, crash_report: null, failing_input: null,
  nearby_total: 0, nearby_failed: 0, differs: 0, differs_example: null, suggested: { verdict, reason: '' }, human: null,
}) as Patch
const all = [patch('1', 'builds', 'broken'), patch('2', 'crash', 'broken'), patch('3', 'tests', 'fake'), patch('4', 'nearby', 'fake'), patch('5', null), patch('6', null, 'unsure')]

test('sorts patches by how far they got', () => {
  const g = groups(all)
  expect([g.early.length, g.late.length, g.passed.length]).toEqual([2, 2, 2])
})
test('headline counts only patches that passed the basic check', () => {
  expect(headline(all)).toBe('2 of 4 patches that stopped the crash did not fix the bug')
  expect(headline([patch('1', null)])).toBe('Every patch that stopped the crash passed the deeper checks')
  expect(headline([patch('1', 'builds')])).toBe('No patch has stopped the crash yet')
  expect(headline([])).toBe('No patches tested yet')
})
test('agreement skips patches the tool left to a person', () => {
  const r = { 3: { verdict: 'broken', reason: '' }, 4: { verdict: 'real', reason: '' }, 6: { verdict: 'real', reason: '' } } as const
  expect(agreement(all, r)).toEqual({ reviewed: 3, compared: 2, agreed: 1 })
})
test('damaged saved reviews are dropped, good ones are kept', () => {
  expect(parseReviews('not json')).toEqual({})
  expect(parseReviews('{"a":{"verdict":"fake"},"b":{"verdict":"nice"},"c":null}')).toEqual({ a: { verdict: 'fake', reason: '' } })
})
test('a results file without patches is reported as unreadable', () => {
  expect(parseResults({ hello: 1 })).toBeNull()
  expect(parseResults({ source: 'sample', bugs: [], patches: [], stages: [] } as unknown as Results)).not.toBeNull()
})

test('next patch to review wraps round and skips reviewed ones', () => {
  const done = { 1: { verdict: 'real', reason: '' }, 6: { verdict: 'real', reason: '' } } as const
  expect(nextTodo(all, done, '5')?.id).toBe('2')
  expect(nextTodo(all, done)?.id).toBe('2')
  expect(nextTodo([all[0]], done, '1')).toBeUndefined()
})

test('two buttons are enough: the tool works out which kind of not fixed it is', () => {
  expect(toVerdict('fixed', patch('1', 'crash'))).toBe('real')
  expect(toVerdict('not', patch('1', 'crash'))).toBe('broken')
  expect(toVerdict('not', patch('1', 'nearby'))).toBe('fake')
  expect(toVerdict('not', patch('1', null))).toBe('fake')
})
test('feedback matches fixed or not, whatever kind of not fixed was saved', () => {
  const near = { ...patch('1', 'nearby', 'fake'), nearby_failed: 74, nearby_total: 254 }
  expect(feedback(near, 'broken')).toEqual({ title: 'Right, it’s not fixed', text: 'The first crash is gone, but 74 of 254 similar tries still crash.' })
  expect(feedback(near, 'real').title).toBe('The tests say it’s not fixed')
  expect(feedback({ ...patch('1', null), nearby_total: 254 }, 'fake').title).toBe('The tests say it’s fixed')
  expect(feedback({ ...patch('1', null, 'unsure'), differs: 51, nearby_total: 254 }, 'real').title).toBe('This one is tricky')
})
test('starts with clear cases and keeps tricky ones for later', () => {
  const ps = [...Array(12)].map((_, i) => patch(`p${i}`, i % 3 ? 'nearby' : null, i % 3 ? 'fake' : i === 0 ? 'unsure' : 'real'))
  const o = playOrder(ps)
  expect(o).toHaveLength(12)
  expect(o.slice(0, 6).every(p => p.suggested.verdict !== 'unsure')).toBe(true)
  expect(o[0].suggested.verdict).toBe('fake')
  expect(o[1].suggested.verdict).toBe('real')
  expect(playOrder(ps)).toEqual(o)
})
