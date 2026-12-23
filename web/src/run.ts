import type { Fix, Run } from './api'
import type { Tone } from './ui'

/** What a program printed, without the final new line. */
export const said = (s: string | null | undefined) => s == null ? null : s.replace(/\\n$/, '').replaceAll('\\n', '\n') || 'nothing'

export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`

export function label(f: Fix) {
  if (f.state !== 'done') return { waiting: 'Waiting', asking: 'Asking the AI', testing: 'Testing' }[f.state]
  if (f.result === 'held') return 'Held up'
  if (f.result === 'broken') return 'Can’t run'
  if (f.result === 'crashed') return f.crashed ? `${f.crashed} crashed` : 'Still crashes'
  return f.changed ? `${f.changed} changed` : 'Answer changed'
}

export const from = (f: Fix) => ({ ai: 'from the AI', you: 'yours', practice: 'example' })[f.source]

/** The first line the fix added, or the one it took out. */
export function changedLine(f: Fix) {
  const line = f.diff.find(l => l[0] === '+') ?? f.diff.find(l => l[0] === '-')
  return line ? (line[0] === '-' ? 'removed: ' : '') + line.slice(1).trim() : null
}

/** Best first: the chosen fix, then what held up, then the smallest failures. */
export function ranked(run: Run) {
  if (run.state === 'working') return run.fixes
  const place = (f: Fix) => f.n === (run.applied?.fix ?? run.decision?.pick) ? 0 : { held: 1, changed: 2, crashed: 3, broken: 4 }[f.result ?? 'broken']
  return [...run.fixes].sort((a, b) => place(a) - place(b) || a.size - b.size || a.n - b.n)
}

export function story(run: Run): { title: string; text: string; tone: Tone } {
  const file = run.file ?? 'your program', tries = run.tries.length
  const held = run.fixes.filter(f => f.result === 'held').length
  if (run.state === 'working') return { title: 'Testing', tone: 'plain', text: run.step === 'original' ? 'First we run your program as it is, to learn what it gets right.' : 'Each fix runs on its own copy. Your real file isn’t touched.' }
  if (run.state === 'stopped') return { title: 'Stopped', tone: 'plain', text: 'You stopped this test. Your file is as it was.' }
  if (run.state === 'failed') return { title: 'Can’t test yet', tone: 'bad', text: run.error?.text ?? 'Something went wrong.' }
  if (run.applied?.undone) return { title: 'Undone', tone: 'plain', text: `${file} is back to how it was, so it still crashes on ${run.crash || 'an empty line'}.` }
  if (run.applied) return { title: 'It’s in your file', tone: 'good', text: `Fix ${run.applied.fix} is now in ${file}. ${run.applied.by === 'auto' ? `We put it in because ${plural(held, 'fix', 'fixes')} passed all ${tries} tries and agreed.` : `It passed all ${tries} tries.`}` }
  const d = run.decision, one = run.fixes[0]
  if (run.kind === 'check' && one) {
    if (one.result === 'held') return { title: 'It held up', tone: 'good', text: `The fix passed all ${tries} tries. That’s strong evidence, not proof.` }
    if (one.result === 'broken') return { title: 'It can’t run', tone: 'bad', text: one.detail }
    if (one.result === 'crashed') return { title: 'Not fixed', tone: 'bad', text: one.detail }
    return { title: 'It changed more', tone: 'ask', text: 'The crash is gone, but some answers that were right are now different.' }
  }
  if (d?.kind === 'apply') return { title: 'Found a fix', tone: 'good', text: `${plural(held, 'fix', 'fixes')} passed all ${tries} tries and gave the same answers. Fix ${d.pick} changes the least.` }
  if (d?.why === 'disagree') return { title: 'You decide', tone: 'ask', text: `${plural(held, 'fix', 'fixes')} stopped the crash, but they give different answers. What should it say when someone types ${d.split?.typed || 'nothing'}?` }
  if (d?.why === 'unstable') return { title: 'You decide', tone: 'ask', text: 'This program gives different answers each time, so we can’t compare it fully. Read the change first.' }
  if (d?.why === 'one') return { title: 'You decide', tone: 'ask', text: `Only one fix passed all ${tries} tries, so there is nothing to compare it with. Read the change first.` }
  return { title: 'No fix yet', tone: 'bad', text: `We tried ${plural(run.fixes.length, 'fix', 'fixes')} and none held up. Your file is as it was.` }
}

/** What happened on one try, in the words of the page. */
export function tryStory(run: Run, f: Fix, i: number) {
  const mark = f.marks?.[i], old = said(run.old[i])
  const now = mark === 'x' ? null : String(i) in f.answers ? said(f.answers[i]) : old
  return { typed: run.tries[i] || 'nothing', before: old, now, mark, unstable: run.unstable.includes(i) }
}

/** The recorded test, as it looked after `step` fixes. */
export function replay(run: Run, step: number): Run {
  if (step > run.fixes.length) return run
  return { ...run, state: 'working', decision: null, step: step < 0 ? 'original' : 'fixes', fixes: run.fixes.map((f, i) => i < step ? f : { ...f, state: i === step ? 'testing' : 'waiting', result: null, marks: null, diff: [], answers: {} }) }
}
