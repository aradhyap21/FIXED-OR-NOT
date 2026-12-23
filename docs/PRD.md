# Product requirements: Fixed or Not

**Status:** works on 24 practice fixes. No AI model has been tested and no users have been interviewed.

Related: [why it exists](CASE_STUDY.md), [detailed requirements](REQUIREMENTS.md), [roadmap](ROADMAP.md).

## Problem

AI writes security fixes faster than people can review them. The easiest test is whether the crash stops, but a fix can pass it and leave the bug in place. In DARPA's AI Cyber Challenge, 38% and 46% of the AI fixes in two reviewed sets [were wrong even though they passed the automatic tests](https://arxiv.org/abs/2602.07666).

A reviewer who trusts the crash test ships a false sense of safety.

## Users

| User | Needs to | Today |
| --- | --- | --- |
| **Security engineer** reviewing AI fixes (primary) | Decide which fixes to accept | *Assumed:* replays the crash, then reads the code |
| **Team choosing an AI model** (secondary) | Know how a model's fixes fail | *Assumed:* compares benchmark scores |
| **Curious visitor** | Understand the problem in a minute | No simple way to see it |

The app's wording is for the visitor and its evidence is for the engineer. The code sits behind one link so that both can use the same screen. Whether that works for engineers is untested.

## Jobs to be done

1. When a fix stops a crash, show me whether the bug is really gone, so I don't accept a fake.
2. When a fix fails, show me the exact input that breaks it, so I can reject it with a reason.
3. When the tool can't tell, say so, so I know where my judgement matters.

## Goals

- Catch fixes that pass the crash test but fail deeper checks.
- Let a person decide on one screen.
- Keep the person's answer separate from the tool's opinion.

## Non-goals

- Writing fixes for production use.
- Finding new security bugs.
- Replacing the reviewer. The tool never makes the final decision.
- Accounts, teams or a live server. One reviewer is enough to test the idea.

## What it does

1. A model, or the practice set, supplies a fix.
2. Five checks run in a sealed container: applies, builds, crash stops, normal inputs work, similar inputs survive.
3. A fix that passes all five is compared with the developer's fix.
4. A person sees one dot per input and answers Fixed or Not fixed.
5. The app then shows what the tests say, and adds the answer to My results.

## Metrics

**Main measure:** of the fixes that stop the crash, the share that fail a deeper check. This is the problem the product exists to expose.

| Type | Metric | Now |
| --- | --- | --- |
| Main | Fixes that stopped the crash but didn't fix the bug | 9 of 21 in the practice set, by design. No AI figure yet |
| Quality | Known answers the checks get right | 24 of 24 |
| Quality | Real fixes wrongly called fake, the costliest mistake | 0 of 10 in the practice set |
| Quality | Person and tool agree | Not collected. Weak evidence, because the dots hint at the answer |
| Usage | Time from opening a fix to answering | Not measured. The app doesn't record it |
| Safety | API keys leaked | 0 found in the files or git history |

There are no targets yet, because there is no baseline until the first AI run.

## Risks

| Risk | Response |
| --- | --- |
| Small, made-up bugs don't represent real ones | Say so in the app. Add real bugs from ARVO |
| A fake slips past all the similar inputs | One practice fake is caught by only 2 of 261. Extreme values now run on every bug. Call the result evidence, not proof |
| The model already knows these bug patterns | Compare models with each other, not with real-world rates |
| The dots sway the reviewer | Don't use agreement as proof. Have an expert judge some fixes from the code alone |
| Code written by a model is unsafe to run | Run it only in a sealed container |
| Similar tools already exist | They score AI systems. This helps one person judge one fix. Interviews must show that this matters |

## Open questions

- Should a safe fix that behaves differently count as fixed?
- How many similar inputs are enough?
- Would a reviewer rather see this inside their code review tool?
