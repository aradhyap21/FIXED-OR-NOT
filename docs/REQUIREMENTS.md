# Requirement analysis

What the product must do, why, and whether it does. Status is from reading the code and tests on 23 December 2026.

**Done** means built and covered by an automatic test. **Built** means the code does it, but no automatic test covers it. **Missing** means not built yet.

## Who needs what

| Person | Need | Requirements |
| --- | --- | --- |
| Security engineer | Know if the bug is gone | F1 to F6 |
| Security engineer | See the evidence and record a decision | F7 to F12 |
| Team choosing a model | Compare models fairly and cheaply | F13 to F15 |
| Visitor | Understand it without help | F7, F8, N6, N7 |
| Project owner | Keep the key, computer and budget safe | N1 to N5 |

These needs come from published research and reasoning, not interviews. Interviews may change them.

## What it must do

| ID | Priority | Requirement | Status | Evidence |
| --- | --- | --- | --- | --- |
| F1 | Must | Reject answers with no complete or changed program, or that turn off the crash detector | Done | `test_checks.py` |
| F2 | Must | Check that the fix builds and the reported crash stops | Done | `test_checks.py` |
| F3 | Must | Check that normal inputs still give the right output | Done | `test_checks.py` |
| F4 | Must | Run about 260 similar inputs, the same ones for every fix to a bug | Done | `test_checks.py` |
| F5 | Must | Compare a passing fix with the developer's fix, and say "not sure" if they differ | Done | `test_checks.py` |
| F6 | Must | Treat a program that never finishes as a failure | Done | `test_checks.py` |
| F7 | Must | Show every input as a dot, and what happened when one is selected | Built | `Dots.tsx`, by mouse, touch or arrow keys |
| F8 | Must | Take the answer with two buttons, Fixed and Not fixed | Built | `Check.tsx` |
| F9 | Must | Hide the tool's opinion until the person answers | Built | `Check.tsx`, G3 |
| F10 | Must | Show the failing input, crash report and both fixes | Built | `Check.tsx` |
| F11 | Must | Keep answers after a reload, and let people copy them out | Built | `App.tsx`, `Results.tsx` |
| F12 | Should | Record why a person answered as they did | Built | `Check.tsx`. Optional, and copied out with the answers |
| F13 | Must | Ask an AI model for fixes without giving away the answer | Done | `test_app.py`. Not yet run with a real model |
| F14 | Should | Continue after a limit or error without repeating finished work | Done | `test_app.py` |
| F15 | Should | Rank several models with one command | Built | `app.py`, `rank` |
| F16 | Could | Use real open-source bugs from ARVO | Missing | Planned |

### The app

| ID | Priority | Requirement | Status | Evidence |
| --- | --- | --- | --- | --- |
| A1 | Must | Test several fixes on separate copies, against the original | Done | `test_fixer.py` |
| A2 | Must | Suggest a fix only when two different ones agree on every try | Done | `test_fixer.py` |
| A3 | Must | Ask the person when fixes disagree, only one passes, or answers vary | Done | `test_fixer.py` |
| A4 | Must | Change a file only with a fix that held up, and only if the file is unchanged | Done | `test_runs.py` |
| A5 | Must | Undo | Done | `test_runs.py` |
| A6 | Must | Keep automatic changes off unless asked | Done | `test_runs.py` |
| A7 | Must | Say what to change when a program can't be tested | Done | `test_fixer.py` |
| A8 | Must | Accept requests only from the signed-in page on this computer | Done | `test_server.py` |
| A9 | Should | Ask an AI for fixes, and again with what failed | Done | `test_runs.py` with a stand-in AI. Not yet run with a real one |
| A10 | Should | Keep a history | Done | `test_runs.py` |
| A11 | Should | Let visitors see it without installing | Built | Recorded tests |

## How well it must do it

| ID | Quality | Requirement | Status | Evidence |
| --- | --- | --- | --- | --- |
| N1 | Security | Send the key only to NVIDIA, and never show it in logs or errors | Done | `test_client.py` |
| N2 | Security | Block commits that contain a key, and scan the history before publishing | Done | `test_secrets.py`, `publish.yml` |
| N3 | Safety | Run model-written code only in Docker, with no network and limited memory and time | Done | `test_sandbox.py` covers network, disk, time, memory, output and faked results |
| N4 | Cost | Stay under 30 calls a minute and 300 a day, counting retries | Done | `test_client.py` |
| N5 | Control | Stop all calls when a `STOP` file exists | Done | `test_client.py` |
| N6 | Access | Work by keyboard, from 320 px wide, in light and dark | Built | `Dots.tsx`, `Check.tsx`. Not tried with a real screen reader |
| N7 | Clarity | A 15-year-old can use it without help | Not tested | Needs real people |
| N8 | Honesty | Say that the practice fixes were not written by AI | Built | `Practice.tsx`, `Results.tsx` |

## Limits we accept

- Bugs are single C files, because the model returns the whole program.
- In the practice set, every bug needs a known correct fix. The app compares with the original program instead.
- The practice game's answers move by copy and paste.
- Runs depend on NVIDIA's free access, which is for testing only.

## Gaps

### Open

| ID | Gap | Why it matters | What we do about it |
| --- | --- | --- | --- |
| G3 | The dots and test results appear before the answer and often give it away | Agreement between person and tool proves little | Accepted. Seeing the evidence is the point of the product, so we never quote agreement as accuracy |

### Closed on 23 December 2026

| ID | Gap | Fix |
| --- | --- | --- |
| G1 | Dots could only be selected with a mouse or by touch | Arrow keys, Home and End move the selection |
| G2 | The app never asked for a reason | An optional "Why?" box after answering |
| G4 | No test ran the Docker sandbox | Tests check that a program in it can't reach a network, can't write to the system, and is stopped if it never ends |
| G5 | Catching a fake could depend on one hand-picked input | Nine extreme values, such as empty, very long and lowest number, now run on every bug |
