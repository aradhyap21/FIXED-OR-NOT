# Plan

| Milestone | Result | Status |
| --- | --- | --- |
| 1. Checks work | 24 sample patches get the right answer | Done |
| 2. Review app | A reviewer can judge every patch | Done |
| 3. Guardrails | Key safety, limits, sealed sandbox | Done |
| 4. First model run | 24 patches from one model | Needs an NVIDIA key |
| 5. Human review | Every patch has a human verdict | After 4 |
| 6. User interviews | Two or three security engineers | Can start now |
| 7. Real bugs | ARVO bugs added | Later |

## What came first, and why

Scores are my estimates from 1 (low) to 5 (high). Value and confidence raise priority; effort lowers it.

| Feature | Value | Confidence | Effort | Order |
| --- | --- | --- | --- | --- |
| Nearby input check | 5 | 5 | 2 | 1 |
| Evidence on the review screen | 5 | 4 | 2 | 2 |
| Hidden suggestion | 4 | 3 | 1 | 3 |
| Model comparison | 3 | 4 | 2 | 4 |
| ARVO bugs | 5 | 3 | 5 | 5 |
| Team accounts | 2 | 2 | 5 | Cut |

## Cuts

- **ARVO real-world bugs.** They matter most for credibility, but each needs its own large Docker image and build. Small bugs proved the method first.
- **Live server.** A static page is free to host and has nothing to attack.
