# Design

The test for every screen: could a 15-year-old use it without help?

## Rules

1. **Left aligned.** Text, titles and button labels.
2. **One icon set.** Lucide, always 1.25 times the text size. The logo is the only other drawing.
3. **One-line titles.** Page titles are at most 17 letters and stay on one line at 320 px. Names of programs may wrap.
4. **Short labels.** One to three words on tabs and buttons.
5. **Equal spacing.** Steps of 8 px. 24 px between things, 24 px inside cards.
6. **Few lines.** Space and tint separate things, not rules and borders. Only boxes you can type in or press have an outline.
7. **One card.** Same tint, corner and padding everywhere.
8. **Same crop.** Every dot picture is 26 by 11, so any two can be compared.
9. **No gradients.**
10. **Keyboard safe.** Boxes use 16 px text so phones don't zoom, the page shrinks for the on-screen keyboard, and every control works by key with a clear outline.

## Words

- Everyday words: fix, try, crash. Never patch, input, fuzzing or verdict in the main flow.
- Say what was found. Never "wrong", and never "proven".
- An error says what to do next and sits beside the box it is about.

## Movement

Each one tells you something. All of it stops when the person asks for less motion.

| Name | Where | Says |
| --- | --- | --- |
| Arrow relay | Main button | This moves you on |
| Letter roll | Tabs | You can press this |
| Square fill | Main button, checkbox | You are on it |
| Tracing lines | Card border | This is being tested, or you can open it |
| Lift and tilt | Cards you can open | It opens |
| Brackets | The chosen fix or answer | This one |
| To-sent buttons | Copy, Put it in | It is done |
| Selection hop | Tabs | Where you are now |
| Loading shimmer | Waiting cards | Still working |

## Tokens

| Role | Light | Dark |
| --- | --- | --- |
| Background | #FFFFFF | #08191C |
| Card | #EDF5F4 | #0F282C |
| Text | #10282C | #E9F3F2 |
| Teal, for the top bar and buttons | #0A434B | #8ED3CF |
| Held up | #0B7F7A | #8ED3CF |
| Crashed | #D01D55 | #FF6D8D |
| Different answer | #A86500 | #F3B63F |
| Worked | #8CC6C3 | #3F8482 |

Type: Source Serif 4 for everything, JetBrains Mono for code. Crashes are large dots, different answers are rings and working tries are small, so colour is never the only signal.

## The practice game

- One question per screen, two buttons that stay in reach.
- What the tests say appears only after the person answers.
- Tricky cases are named as tricky.
- The order is mixed. The first is clearly not fixed, the second clearly fixed.
- Keys: 1 for Fixed, 2 for Not fixed, Enter for Next, arrows to move between dots.

## The separate page for web apps

`site/` follows the rules and words above, with its own look so nobody takes it for the game.

- **The picture is a door.** Open with light coming through means Ben got in. Shut means he was kept out. The words say it too.
- **Colours:** wall #2443C4, floor #1A3299, frame #14256F, light #FFCF3F. Yellow on a door always means open.
- **Movement:** only the doors move, and they stop when the person asks for less motion.
- **Type:** the same Source Serif 4, using its large display cut for titles.
