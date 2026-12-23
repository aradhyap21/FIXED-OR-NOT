# Research

## Background

- [Prescera Labs, Proof by exploit](https://www.presceralabs.ai/blog/proof-by-exploit): AI-found bugs should come with a working proof and a candidate patch. It says correct patches are still hard for AI.
- [On the Reliability of LLM-Based Vulnerability Patching Benchmarks](https://arxiv.org/pdf/2610.10150): a patch can satisfy an automatic test by dodging the crash or special-casing the input.
- [ARVO](https://github.com/n132/arvo): thousands of real, repeatable bugs with the developers' fixes. The planned source for the next release.

## Evidence behind the case study

Checked on 23 December 2026. "Opened" means the page itself was read. "Search only" means the figure came from search results that quoted the page, so open the link before relying on it.

| Claim | Source | Checked |
| --- | --- | --- |
| Shellshock's first fix was incomplete | [Ubuntu, CVE-2014-7169](https://ubuntu.com/security/CVE-2014-7169) | Opened |
| Log4j 2.15.0 was an incomplete fix; the leftover bug scored 9.0 | [Ubuntu, CVE-2021-45046](https://ubuntu.com/security/CVE-2021-45046) | Opened |
| 17 of 41 zero-days in 2022 were variants of reported bugs | [Google Security Blog](https://security.googleblog.com/2023/07/the-ups-and-downs-of-0-days-year-in.html) | Search only |
| Incomplete fixes led to new attacks | [Project Zero, June 2022](https://projectzero.google/2022/06/2022-0-day-in-wild-exploitationso-far.html) | Search only |
| AI fixes submitted in 45 minutes on average | [DARPA](https://darpa.mil/news/2025/aixcc-results) | Search only |
| 20 of 53 and 26 of 57 AI fixes passed automatic tests but were wrong | [Study of the AI Cyber Challenge](https://arxiv.org/abs/2602.07666) | Search only |
| About 60% passed the first checks, 5 to 11% the deeper ones | [Meta, AutoPatchBench](https://engineering.fb.com/2025/04/29/ai-research/autopatchbench-benchmark-ai-powered-security-fixes/) | Search only |
| Meta's deeper checks may reject good fixes | [PatchBench](https://arxiv.org/abs/2609.04075) | Search only |

## Other tools

- [AutoPatchBench](https://engineering.fb.com/2025/04/29/ai-research/autopatchbench-benchmark-ai-powered-security-fixes/) from Meta scores AI repair of bugs found by fuzzing.

Benchmarks like this rank systems. This project focuses on the reviewer: it shows why one patch failed and records a human decision.

## Interviews

None done yet. Talk to two or three people who review security patches. Ask about what they did, not what they would like.

1. Tell me about the last security patch you reviewed. How did you decide?
2. When did a fix turn out not to be a fix? How did you find out?
3. What do you do with a patch written by AI that you don't do with one from a colleague?
4. *(Show one patch review.)* What would you check next? What is missing?
5. If this tool and you disagreed, what would you need to see to change your mind?

| Person | Role | Key quote | What it changes |
| --- | --- | --- | --- |
| | | | |
