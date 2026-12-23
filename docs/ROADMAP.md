# Roadmap

Ordered by what we most need to learn. There are no dates, because the next steps depend on an NVIDIA key and other people's time. Each step ends when its question is answered.

## Done

| Step | Result |
| --- | --- |
| Checks | All 24 practice fixes get the right answer |
| Review app | A person can judge every fix on one screen |
| Safety | Key protection, call limits and a sealed container |

## Now: is the problem real, and does anyone care?

| Step | Finished when | Needs |
| --- | --- | --- |
| Put the site online | The public link opens | Pages turned on in the repository settings |
| Interview 2 or 3 security engineers | The table in RESEARCH.md is filled in | People to talk to |
| First AI run | One model has written 24 fixes, and the main measure has a real number | An NVIDIA key and Docker |
| Review those fixes by hand | Every fix has a person's answer | The first AI run |

**Decide next:** if the model writes almost no fakes, these bugs are too easy, so go straight to real ones. If engineers say this isn't their problem, stop and rethink who it is for.

## Next: make the evidence trustworthy

| Step | Why | Gap |
| --- | --- | --- |
| Add extreme values to every bug's inputs | One fake was caught by only 2 of 254 inputs | G5 |
| Test the Docker sandbox itself | AI code will run in it. Do this before the first AI run if possible | G4 |
| Select dots with the keyboard | The design promises it | G1 |
| Let reviewers add a reason | It is one of the three main jobs | G2 |
| Compare 2 or 3 models | Shows whether fakes are one model's habit or common to all | |

Gaps are explained in [REQUIREMENTS.md](REQUIREMENTS.md#gaps).

## Later: does it work on real software?

| Step | Why it waits |
| --- | --- |
| Add 5 to 10 real bugs from [ARVO](https://github.com/n132/arvo) | Matters most for trust, but each bug needs its own large Docker image, and the whole-program prompt won't fit big projects |
| Show results inside a code review tool | Only if the interviews ask for it |

## Order, and why

Scores are estimates from 1 (low) to 5 (high). Value and confidence raise priority; effort lowers it.

| Work | Value | Confidence | Effort |
| --- | --- | --- | --- |
| Interviews | 5 | 4 | 2 |
| First AI run | 5 | 4 | 2 |
| Extreme values | 4 | 5 | 1 |
| Sandbox test | 4 | 5 | 1 |
| Reviewer's reason | 3 | 3 | 1 |
| Keyboard dots | 3 | 5 | 2 |
| Real bugs from ARVO | 5 | 3 | 5 |

## Not doing

- **Accounts and teams.** One reviewer is enough to test the idea.
- **A live server.** A static page is free to host and has nothing to attack.
- **Writing production fixes.** The product judges fixes. It doesn't sell them.
