import { type Finding, type WebDecision, type WebFix, type WebRow, type WebRun, untried } from '../../web/src/api'

export type Door = { id: string; title: string; before: Finding; after: Finding | null; state: Finding['state'] }

const curly = (s: string) => s.replaceAll("'", '’')

/** One door for each break-in. With a fix chosen, it shows what happened when the same break-in was tried again. */
export function doors(run: WebRun, fix: WebFix | null): Door[] {
  // The engine only lists some holes while they are there, such as a key in the code. It counts one that is gone as closed.
  const again = (f: Finding): Finding | null => {
    if (!fix) return null
    const found = fix.findings?.find(x => x.id === f.id)
    if (found) return found
    if (fix.closed.includes(f.id)) return { ...f, state: 'safe', detail: 'It was not there any more.', request: f.request, response: '' }
    if (fix.still.includes(f.id)) return f
    return { ...f, state: 'skipped', detail: 'This was not tried again.', response: '' }
  }
  const seen = new Set(run.baseline?.findings.map(f => f.id))
  const all: Door[] = (run.baseline?.findings ?? []).map(before => { const after = again(before); return { id: before.id, title: curly(before.title), before, after, state: (after ?? before).state } })
  // A fix can open something that never showed up before.
  for (const f of fix?.findings ?? []) if (!seen.has(f.id) && f.state === 'open') all.push({ id: f.id, title: f.title, before: { ...f, state: 'safe', detail: 'This was not a way in before the fix.', response: '' }, after: f, state: 'open' })
  return all
}

export const openCount = (all: Door[]) => all.filter(d => d.state === 'open').length
export const says = (state: Finding['state']) => ({ open: 'Got in', safe: 'Kept out', skipped: 'Not tried', error: 'Couldn’t try' })[state]

/** What the page says about a whole check. Never "safe" and never "proven". */
export function story(run: WebRun): { title: string; text: string } {
  const open = run.baseline?.open.length ?? 0, app = run.app ?? 'the sample app', d = run.decision
  const missed = untried(run.baseline?.findings.filter(f => f.state === 'skipped').length ?? 0)
  if (run.state === 'working') return { title: 'Ben is trying', text: run.step === 'attacking' ? 'He is trying every way in, on a sealed copy with no internet.' : 'Each fix gets a fresh copy, and Ben tries every way in again.' }
  if (run.state === 'stopped') return { title: 'Stopped', text: 'You stopped this check. Nothing in your app was changed.' }
  if (run.state === 'failed') return { title: 'Can’t check it', text: run.error?.text ?? 'Something went wrong. Try again.' }
  if (run.applied?.undone) return { title: 'Put back', text: `${app} is back to how it was.` }
  if (run.applied) return { title: 'The fix is in', text: `Fix ${run.applied.fix} is now in ${app}. You can undo it while the files stay unchanged.` }
  if (d?.kind === 'scan') return open ? { title: 'Ben got in', text: `He found ${open} way${open === 1 ? '' : 's'} into ${app}. Ask for a fix, or paste your own and check it.${missed}` }
    : missed ? { title: 'Not all tried', text: `Ben didn’t get in, but${missed} Check the map.` } : { title: 'Ben stayed out', text: 'None of the break-ins worked. That is strong evidence, not proof.' }
  if (d?.kind === 'apply') return { title: 'Two fixes held', text: `Both closed all ${open} way${open === 1 ? '' : 's'} in. Fix ${d.pick} changes the least. Read it, then decide.${missed}` }
  if (d?.kind === 'ask') return { title: 'You decide', text: `Only one fix held, so nothing backs it up. Read the change before you trust it.${missed}` }
  return { title: 'No fix held', text: `Ben still got in, something else opened, or the app broke. ${app} is as it was.` }
}

export function fixLabel(f: WebFix) {
  if (f.state !== 'done') return { waiting: 'Waiting', asking: 'Asking the AI', testing: 'Ben is trying' }[f.state]
  return { held: 'Held up', open: `${f.still.length} not closed`, 'broke-more': 'Opened a new way in', 'broke-app': 'Broke the app', 'cant-run': 'Can’t run' }[f.result ?? 'cant-run']
}
export const fixFrom = (f: WebFix) => ({ ai: 'from the AI', you: 'yours', example: 'written by hand' })[f.source]

export function rowLabel(r: WebRow) {
  if (r.state !== 'working' && r.state !== 'done') return r.state === 'failed' ? 'Couldn’t check' : 'Stopped'
  if (r.state === 'working') return 'Checking now'
  if (r.applied) return 'The fix is in'
  const by: Record<WebDecision['kind'], string> = { apply: 'Two fixes held', ask: 'You decide', none: 'No fix held', scan: r.open ? `Ben got in ${r.open} way${r.open === 1 ? '' : 's'}` : r.skipped ? 'Not all tried' : 'Ben stayed out' }
  return r.decision ? by[r.decision] : 'Done'
}

/** The three endings, in the same terms as decide() in fakefix/web/fixer.py. */
export const ENDINGS = [
  { held: 'None', title: 'Your app is left alone', text: 'Every fix left a way in, opened a new one, or broke the app for the people who use it.' },
  { held: 'One', title: 'You read it first', text: 'It closed everything, but nothing backs it up. Read the change, then decide.' },
  { held: 'Two', title: 'It suggests the smaller one', text: 'Two different fixes closed everything. The one that changes less is the easier one to read.' },
]

/** Real lines from the sample app and from the fix that held. */
export const CHANGES = [
  { name: 'The login', before: `q = ("SELECT id FROM users WHERE username='%s' AND password='%s'"\n     % (body.get("username", ""), body.get("password", "")))`, after: `row = db.execute("SELECT id FROM users WHERE username=? AND password=?",\n                 (body.get("username", ""), body.get("password", "")))`, why: 'Ben typed a piece of database code as his name, and the app ran it. Now it is only a name.' },
  { name: 'The sign-up', before: `role = body.get("role", "user")`, after: `(body.get("username"), body.get("password"), "user")`, why: 'Ben added “role: admin” when he signed up, and the app believed him. Now everyone starts as a user.' },
  { name: 'The notes', before: `if not row: return self.reply(404, {"error": "gone"}, origin)`, after: `if not row or row[1] != me["id"]: return self.reply(404, {"error": "gone"})`, why: 'The app checked that the note existed, but not whose it was. Now it checks both.' },
]
