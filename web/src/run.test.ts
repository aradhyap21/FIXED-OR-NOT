import { expect, test } from 'vitest'
import { DEMOS, type Run } from './api'
import { changedLine, label, ranked, replay, said, story, tryStory } from './run'

const { agree, disagree, none } = DEMOS

test('every recorded example leads to its own ending', () => {
  expect([agree, disagree, none].map(r => story(r).title)).toEqual(['Found a fix', 'You decide', 'No fix yet'])
})
test('titles stay short enough for one line on a small phone', () => {
  const applied: Run = { ...agree, applied: { fix: 4, by: 'auto', at: '', undone: false } }
  const all: Run[] = [agree, disagree, none, applied, { ...applied, applied: { ...applied.applied!, undone: true } }, { ...agree, state: 'working' }, { ...agree, state: 'failed' }, { ...agree, state: 'stopped' },
    ...agree.fixes.map(f => ({ ...agree, kind: 'check' as const, fixes: [f] }))]
  for (const r of all) expect(story(r).title.length).toBeLessThanOrEqual(17)
})
test('the chosen fix comes first and failures last', () => {
  expect(ranked(agree).map(f => f.n)).toEqual([4, 3, 2, 1])
  expect(ranked({ ...agree, state: 'working' }).map(f => f.n)).toEqual([1, 2, 3, 4])
})
test('a try shows what the program said before and says now', () => {
  const [abs, seven] = agree.fixes
  expect(tryStory(agree, abs, abs.marks!.indexOf('x'))).toMatchObject({ typed: '-2147483648', before: null, now: null })
  const i = seven.marks!.indexOf('d'), t = tryStory(agree, seven, i)
  expect([t.before, t.now]).toEqual(['price 40', 'no such item'])
  const same = seven.marks!.split('').findIndex((m, k) => m === '.' && agree.old[k] !== null)
  expect(tryStory(agree, seven, same).now).toBe(said(agree.old[same]))
})
test('labels and changed lines are short', () => {
  expect(agree.fixes.map(label)).toEqual(['1 crashed', '19 changed', 'Held up', 'Held up'])
  expect(changedLine(agree.fixes[0])).toBe('int item = abs(atoi(text));')
})
test('a replay never shows a result before its time', () => {
  const r = replay(agree, 1)
  expect(r.fixes.map(f => f.state)).toEqual(['done', 'testing', 'waiting', 'waiting'])
  expect([r.state, r.decision, r.fixes[1].result, r.fixes[1].marks]).toEqual(['working', null, null, null])
  expect(replay(agree, 5)).toBe(agree)
})
