# Product requirements: Fixed or Not

## Problem

AI finds and patches bugs faster than people can review. The easiest test of a patch is whether the crash stops. A patch can pass that test and still leave the bug in place. A reviewer who trusts it ships a false sense of safety.

## User

**Primary:** a security engineer who reviews many AI-written patches and must decide which to accept.
**Secondary:** a team training or choosing a patching model, who needs to know how its patches fail.

*Assumption, not yet tested:* reviewers find evidence (a failing input) more useful than a score. The interview script in RESEARCH.md tests this.

## Jobs to be done

1. When a patch stops a crash, show me whether the bug is really gone, so I don't accept a fake fix.
2. When a patch fails, show me the exact input that breaks it, so I can reject it with a reason.
3. When the tool can't tell, say so, so I know where my judgement matters.

## Goals

- Catch patches that pass the crash test but fail deeper checks.
- Let a reviewer reach a verdict on one screen.
- Record human verdicts separately from the tool's suggestions.

## Non-goals

- Writing patches for production use.
- Replacing the reviewer. The tool never gives a final verdict.
- Finding new vulnerabilities.

## Requirements

| Priority | Requirement | Done when |
| --- | --- | --- |
| Must | Run five checks on each patch | All 24 sample patches get their known answer |
| Must | Show the failing input and crash report | "Show the code" has both, or the wrong output |
| Must | Compare the patch with the developer fix | "Show the code" puts both side by side |
| Must | Show every similar input, not only a count | Each input is a dot, and selecting it shows what happened |
| Must | Answer with one of two buttons | Fixed and Not fixed are visible without scrolling |
| Must | A 15-year-old can use it without help | The words program, crash and fix are enough. Code stays hidden until opened. *Not yet tested with real people* |
| Must | Record a human verdict | It survives a reload and can be exported |
| Must | Hide the tool's suggestion until the reviewer decides | Suggestion is absent before saving |
| Must | Protect the API key and limit calls | Guardrail tests pass |
| Should | Continue a run after a limit or error | No finished patch is requested twice |
| Should | Compare free models | One command prints a ranking |
| Could | Use real open-source bugs from ARVO | Next release |
| Won't, for now | Accounts, teams, live server | One reviewer is enough to test the idea |

## Metrics

**Main measure:** the share of patches that pass the crash test but fail a deeper check. This is the problem the product exists to expose.

| Type | Metric | Why |
| --- | --- | --- |
| Quality | Tool and human agreement | Shows if suggestions can be trusted |
| Quality | Real fixes wrongly called fake | The costliest mistake, because it wastes good work |
| Usage | Time from opening a patch to a verdict | Shows if the evidence is clear. Not measured yet |
| Guardrail | Key leaks | Must stay at zero |

No targets are set. There is no baseline until the first model run.

## Risks

| Risk | Response |
| --- | --- |
| Small, made-up bugs don't represent real ones | Say so in the app. Add ARVO bugs next |
| The model may know common bug patterns | Compare models with each other, not with real-world rates |
| The suggestion biases the reviewer | Hide it until the verdict is saved |
| Model-written code is unsafe to run | Run it only in a sealed container |

## Open questions

- Should a safe patch that behaves differently count as a real fix?
- How many similar inputs are enough before a reviewer trusts the result?
- Would a reviewer use this inside their code review tool instead?
