# Constraints

Things that are fixed. If a change needs one of these to move, record it in [DECISIONS.md](DECISIONS.md) first.

## Safety

- Code from a person or an AI runs only in the sealed container. No Docker, no test.
- The AI never decides, runs or applies anything.
- Your file changes only when you press the button, or when you turned on "Put it in for me" for that test and two different fixes agree.
- Every change to a file can be undone while the file is untouched.
- The key goes only to `integrate.api.nvidia.com`.
- The server listens only on this computer.

## Honesty

- Passing is "strong evidence, not proof", everywhere.
- Recorded tests are labelled as recorded. Hand-written fixes are labelled as such.
- No claim about AI until a real model has been run.

## Limits in the code

| Limit | Value | Where |
| --- | --- | --- |
| Program size | 40,000 characters | `fixer.py` |
| Typed text | 200 characters | `fixer.py` |
| Fixes from the AI | 4 per test | `fixer.py` |
| Tries | about 260 | `checks.py` |
| Time for one try | 2 seconds, and 3 hangs end the test | `sandbox.py` |
| Container | 1 GB memory, 64 processes, 128 KB output per try | `sandbox.py` |
| AI calls | 30 a minute, 300 a day | `limits.toml` |
| Changes through the API | 60 a minute | `server.py` |
| Session | 12 hours | `server.py` |
| Saved tests | 50 | `runs.py` |

## Technical

- Python 3.11 or newer with no packages. Node 22 only to build the page.
- One C file that reads typed text and prints text. No extra libraries, files, network or arguments.
- One person, one computer, one test at a time.
- The page is one file with no outside requests.

## Design

- Works from 320 px wide, by keyboard, in light and dark, and with motion turned off.
- The look follows [DESIGN.md](DESIGN.md).
