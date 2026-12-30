# Roadmap

Ordered by what we most need to learn. There are no dates, because the next steps depend on an NVIDIA key and other people's time. Each step ends when its question is answered.

## Done

| Step | Result |
| --- | --- |
| Checks | All 24 practice fixes get the right answer |
| Review app | A person can judge every fix on one screen |
| Safety | Key protection, call limits and a sealed container with tested network and disk limits |
| App | Tries several fixes on copies, compares them, and applies one with Undo |
| Website | Live at [aradhyap21.github.io/FIXED-OR-NOT](https://aradhyap21.github.io/FIXED-OR-NOT/) |
| Stronger evidence | Extreme values run on every bug, dots work by keyboard, and people can say why |
| App check | A real web app is checked the same way: two users break into a sealed copy, fixes are tested one by one, and one is applied only when two agree |

## What the app check looks for now

It drives a real app and proves each hole by going through it. Covered today:

| Hole | How it's shown |
| --- | --- |
| One user reads another's data | Ben opens and deletes Ann's note |
| No sign-in needed | A stranger reads a note with no login |
| Admin page left open | A normal user reaches `/admin/users` |
| Secret in the code | A key is found by reading the files, and leaks in an answer |
| Make yourself an admin at sign-up | An extra `role` field is accepted |
| Database trick through a login | A made-up login string signs in |
| A sign-in that can be guessed | Ben changes his own sign-in a little and becomes Ann |
| Any website trusted | A fake site reads signed-in answers |

Still to add, in the order the holes hurt most: broken links in a chain of requests, file uploads that run, too much power given to an AI step, and the rest of the list in [CONSTRAINTS.md](CONSTRAINTS.md). Each needs a safe way to show it inside the sealed box.

## Now: is the problem real, and does anyone care?

| Step | Finished when | Needs |
| --- | --- | --- |
| Watch 3 people use the app | Each can fix `price.c` without help, or we know what stopped them | People who read a little C |
| Try the AI for real | "Ask an AI" has fixed the sample, and we know how often fixes agree | An NVIDIA key |
| Try Windows and Mac | The checklist passes on both | Two computers |
| Interview 2 or 3 security engineers | The table in RESEARCH.md is filled in | People to talk to |
| First AI run | One model has written 24 fixes, and the main measure has a real number | An NVIDIA key and Docker |
| Review those fixes by hand | Every fix has a person's answer | The first AI run |

**Decide next:** if the model writes almost no fakes, these bugs are too easy, so go straight to real ones. If engineers say this isn't their problem, stop and rethink who it is for.

## Next: make the evidence trustworthy

| Step | Why |
| --- | --- |
| Compare 2 or 3 models | Shows whether fakes are one model's habit or common to all |

What is still open is in [REQUIREMENTS.md](REQUIREMENTS.md#gaps).

## Later: does it work on real software?

| Step | Why it waits |
| --- | --- |
| Add 5 to 10 real bugs from [ARVO](https://github.com/n132/arvo) | Matters most for trust, but each bug needs its own large Docker image, and the whole-program prompt won't fit big projects |
| Show results inside a code review tool | Only if the interviews ask for it |
| Programs with several files, or other languages | Needs a build step per project. Wait until one file is clearly useful |
| Ask two different AIs | Fixes from one AI can share a mistake, so agreement would mean more |

## Order, and why

Scores are estimates from 1 (low) to 5 (high). Value and confidence raise priority; effort lowers it.

| Work | Value | Confidence | Effort |
| --- | --- | --- | --- |
| Interviews | 5 | 4 | 2 |
| First AI run | 5 | 4 | 2 |
| Real bugs from ARVO | 5 | 3 | 5 |

## Not doing

- **Accounts and teams.** One reviewer is enough to test the idea.
- **A public server that runs code.** The app runs on your computer, and the public site only plays recordings.
- **Applying a fix without evidence.** If the tests can't settle it, a person does.
