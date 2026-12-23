# Case study: when a fixed crash isn't a fixed bug

## The short version

AI can now write security fixes in minutes. The easiest way to test a fix is to replay the crash and see if it stops. That test is easy to pass without fixing the bug. Fixed or Not tests each fix about 260 more ways and shows a person what happened.

## It happened before AI

**Shellshock, 2014.** Bash, the command shell on most Linux computers, let attackers run commands through specially written settings. A fix came out as CVE-2014-6271. It was not complete, so a second entry was needed. In the [official description](https://ubuntu.com/security/CVE-2014-7169), CVE-2014-7169 "exists because of an incomplete fix for CVE-2014-6271".

**Log4Shell, 2021.** Log4j is a logging library used in a huge amount of Java software. Its first fix, version 2.15.0, was ["incomplete in certain non-default configurations"](https://ubuntu.com/security/CVE-2021-45046). The leftover bug got its own entry, CVE-2021-45046, with a severity of 9.0 out of 10. Teams that had just updated had to update again.

**Attackers look for this.** Google counted 41 bugs in 2022 that attackers used before a fix existed. [17 of them were variants of bugs already reported](https://security.googleblog.com/2023/07/the-ups-and-downs-of-0-days-year-in.html). In a review earlier that year, Google's Project Zero [blamed incomplete fixes](https://projectzero.google/2022/06/2022-0-day-in-wild-exploitationso-far.html), including some that stopped the demonstration attack but not its cause.

## AI makes it a bigger problem

**DARPA's AI Cyber Challenge, 2025.** Teams built AI systems that find and fix bugs in real open-source software. They [submitted fixes in 45 minutes on average](https://darpa.mil/news/2025/aixcc-results). Researchers then checked, by hand, fixes that had already passed the automatic tests. In the two sets they reported, [20 of 53 and 26 of 57 were still wrong](https://arxiv.org/abs/2602.07666). That is 38% and 46%.

**Meta's AutoPatchBench, 2025.** On the smaller version of its test, AI models produced a fix that passed the first checks [about 60% of the time](https://engineering.fb.com/2025/04/29/ai-research/autopatchbench-benchmark-ai-powered-security-fixes/). After deeper checks, 5 to 11% were left. Not all of that drop is bad fixes: [other researchers argue](https://arxiv.org/abs/2609.04075) that Meta's deeper checks can also reject good ones.

So writing fixes got fast, and passing the tests still doesn't settle the question. Someone has to look, and that person needs better evidence than "the crash stopped".

## What the same mistake looks like here

This example is from the project's own practice set. A program adds, removes and stamps labels on a parcel. Labels can be removed in two ways: `S` (strip) and `T` (move into a tunnel). Stamping after a removal crashed it, and the reported input was `HSM`.

One fix cleans up after `S`:

```diff
         case 'S':
             p->header = NO_HEADER;
+            p->header_len = 0;
             break;
```

| Check | Result |
| --- | --- |
| The reported crash, `HSM` | Works now |
| Three normal inputs | All correct |
| 263 similar inputs | **75 still crash**, starting with `HTM` |

The fix forgot `T`. A crash test would accept it. In the app, 75 large pink dots make the problem visible without reading any code.

## What was built

1. **Five checks.** Does the fix apply, does it build, does the crash stop, do normal inputs still work, and do similar inputs survive?
2. **A comparison** with the developer's fix. If nothing crashes but the answers differ, the tool says it isn't sure.
3. **One screen per fix.** Every dot is one try, and there are two buttons: Fixed and Not fixed.

4. **An app** that uses the same idea on your own program: try several fixes on copies, compare them, and put one in only when the evidence allows it.

The main choices and their costs are in [DECISIONS.md](DECISIONS.md).

## Results so far

The practice set has 24 fixes for 8 small programs, written by hand with known answers.

- The checks gave the known answer on all 24.
- 21 of the 24 stopped the reported crash. **9 of those 21 did not fix the bug.** Eight still crashed on similar inputs, and one broke normal use.
- Two more never crashed but behaved differently, so the tool left them to a person.

The mistakes were put in on purpose, so 9 of 21 **says nothing about how often AI gets it wrong**. It shows that the checks catch what a crash test misses. No AI model has been tested yet.

## What it taught us

**A few well-chosen inputs matter more than many random ones.** One fix for the price list program was caught by only 2 of 254 inputs. One was picked by hand: `-2147483648`, the lowest number the program can hold. The other was a random variation of it. When we took the hand-picked inputs away, the fake passed every check. So the tool now tries extreme values like this on every program, whether or not someone thinks of them.

**The dots may give away the answer.** The app hides its opinion until you decide, but the dots come first and often make it obvious. A person agreeing with the tool is therefore weak proof that the tool is right.

## What isn't known yet

- How often real AI models write fakes in this test.
- Whether the method works on large, real programs.
- Whether security engineers find it useful. None have been interviewed.

The [roadmap](ROADMAP.md) takes these in order.

## How it was built

With Claude, from my direction.

Where each outside fact comes from, and how it was checked, is in [RESEARCH.md](RESEARCH.md).
