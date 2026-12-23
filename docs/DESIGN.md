# Design

## Idea

A program crashed, someone fixed it, and we tried it about 260 more times. Every dot is one try. Is it fixed, or not?

The test for every screen: could a 15-year-old use it without help?

## Flow

Start → one fix on one screen → Fixed or Not fixed → what the tests say → Next → My results

## Rules

- **One question per screen, two buttons.** They stay in reach at the bottom.
- **Everyday words.** Say fix, try and crash. Never say patch, input, fuzzing or verdict in the main flow.
- **Story first.** What the program does, what made it crash, what happened when we tested the fix.
- **Facts before opinion.** What the tests say appears only after the person answers.
- **Kind feedback.** Never "wrong". Say what the tests found, and offer to change the answer.
- **Tricky cases are named as tricky.** The app doesn't pretend there is one right answer.
- **Experts lose nothing.** Code, test log and crash report are one click away.

## Order

Fixes are mixed so there is no pattern. The first is clearly not fixed, the second clearly fixed, and tricky ones come later.

## Tokens

| Role | Light | Dark |
| --- | --- | --- |
| Background | #FFFFFF | #08191C |
| Text | #10282C | #E9F3F2 |
| Teal, for the header and buttons | #0A434B | #8ED3CF |
| Crashed | #D01D55 | #FF6D8D |
| Different answer | #A86500 | #F3B63F |
| Worked | #8CC6C3 | #3F8482 |

Crashes are large dots, different answers are rings, and working tries are small, so colour is never the only signal. Type: Figtree, with JetBrains Mono for code.

## Access

Works from 320 px wide, by keyboard, in light and dark. Keys: 1 for Fixed, 2 for Not fixed, Enter for Next, and arrow keys to move between dots.
