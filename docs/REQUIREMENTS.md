# Requirement analysis

What the product must do, why, and whether it does. Status is from reading the code and tests on 23 December 2026.

**Done** means built and covered by an automatic test. **Built** means the code does it, but no automatic test covers it. **Partly** and **Missing** are explained under Gaps.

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
| F4 | Must | Run about 250 similar inputs, the same ones for every fix to a bug | Done | `test_checks.py` |
| F5 | Must | Compare a passing fix with the developer's fix, and say "not sure" if they differ | Done | `test_checks.py` |
| F6 | Must | Treat a program that never finishes as a failure | Done | `test_checks.py` |
| F7 | Must | Show every input as a dot, and what happened when one is selected | Partly | G1 |
| F8 | Must | Take the answer with two buttons, Fixed and Not fixed | Built | `Check.tsx` |
| F9 | Must | Hide the tool's opinion until the person answers | Built | `Check.tsx`, G3 |
| F10 | Must | Show the failing input, crash report and both fixes | Built | `Check.tsx` |
| F11 | Must | Keep answers after a reload, and let people copy them out | Built | `App.tsx`, `Results.tsx` |
| F12 | Should | Record why a fix was rejected | Missing | G2 |
| F13 | Must | Ask an AI model for fixes without giving away the answer | Done | `test_app.py`. Not yet run with a real model |
| F14 | Should | Continue after a limit or error without repeating finished work | Done | `test_app.py` |
| F15 | Should | Rank several models with one command | Built | `app.py`, `rank` |
| F16 | Could | Use real open-source bugs from ARVO | Missing | Planned |

## How well it must do it

| ID | Quality | Requirement | Status | Evidence |
| --- | --- | --- | --- | --- |
| N1 | Security | Send the key only to NVIDIA, and never show it in logs or errors | Done | `test_client.py` |
| N2 | Security | Block commits that contain a key, and scan the history before publishing | Done | `test_secrets.py`, `publish.yml` |
| N3 | Safety | Run model-written code only in Docker, with no network and limited memory and time | Partly | G4 |
| N4 | Cost | Stay under 30 calls a minute and 300 a day, counting retries | Done | `test_client.py` |
| N5 | Control | Stop all calls when a `STOP` file exists | Done | `test_client.py` |
| N6 | Access | Work by keyboard, from 320 px wide, in light and dark | Partly | G1 |
| N7 | Clarity | A 15-year-old can use it without help | Not tested | Needs real people |
| N8 | Honesty | Say that the practice fixes were not written by AI | Built | `Start.tsx`, `Results.tsx` |

## Limits we accept

- Bugs are single C files, because the model returns the whole program.
- Every bug needs a known correct fix to compare with.
- The website is static, so answers move by copy and paste.
- Runs depend on NVIDIA's free access, which is for testing only.

## Gaps

| ID | Gap | Why it matters | Smallest fix |
| --- | --- | --- | --- |
| G1 | Dots can only be selected with a mouse or by touch. DESIGN.md promises keyboard use | Keyboard and screen reader users get the totals but can't inspect an input | Let the arrow keys move the selection |
| G2 | The results file has room for a reason, but the app never asks for one | "Reject it with a reason" is one of the three main jobs | One optional text box after answering |
| G3 | The dots and test results appear before the answer and often give it away | Agreement between person and tool proves little | Don't quote agreement as accuracy |
| G4 | Tests confirm that model code is refused outside Docker, but none runs the Docker sandbox itself | A wrong setting there would go unnoticed | One test that runs a program in Docker and checks it can't reach the network |
| G5 | Similar inputs depend on a few chosen by hand. One fake was caught by 2 of 254 | A weaker hand-picked list would miss it | Always include the largest, smallest and empty values for each bug |
