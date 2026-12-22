# Case study: when a fixed crash isn't a fixed bug

**Problem.** AI writes security patches faster than people can check them. Stopping the crash is the easy test, and a patch can pass it without fixing anything.

**Insight.** [MY INPUT: what made you choose this problem? What did a security engineer tell you?]

**Product.** Five checks per patch, then a review screen with the evidence. The third check is where a basic test ends. The last two are where fake fixes show up.

**Key decision.** The tool hides its suggestion until the reviewer has decided. [MY INPUT: do you agree with this trade-off? What would you change?]

**What I cut.** Real open-source bugs and team accounts. [MY INPUT: would you make the same cut again?]

**Result.** The checks gave the known answer on all 24 sample patches. AI model results: [add after the first run: X of Y patches that stopped the crash did not fix the bug].

**What I would do next.** [MY INPUT: your top priority, and how you would measure it]

**How it was built.** With Claude, from my direction. [MY INPUT: which choices were yours?]
