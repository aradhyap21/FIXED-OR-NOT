# Flow

## Fix a program

```mermaid
flowchart TD
  A[Choose a program, what crashes it, and where fixes come from] --> B[Run the original twice]
  B -->|Doesn't build, or doesn't crash| A
  B --> C[Run each fix on its own copy]
  C --> D{How many held up?}
  D -->|None| E[No fix yet: ask for more, or write your own]
  D -->|One| F[You decide]
  D -->|Several, same answers| G[Found a fix: the smallest]
  D -->|Several, different answers| F
  G -->|Put it in for me is on| H[In your file, with Undo]
  G -->|Off| I[You press the button] --> H
  F --> I
```

If the program gives different answers each time it runs, the app always asks, because it can't compare fully.

## Every screen

| Address | Screen | Main action |
| --- | --- | --- |
| `#start` | Is it really fixed? | Fix a program |
| `#find` | Fix a program | Test the fixes |
| `#check` | Check a fix | Test this fix |
| `#run-…` | One test, live and afterwards | Put it in your file |
| `#demo-…` | A recorded test | Play again |
| `#history` | Your last 50 tests | Open one |
| `#practice`, `#patch-…`, `#results` | The practice game | Fixed or Not fixed |
| `#setup` | What the app needs | Look again |

## One request

1. You press "Test the fixes". The page sends the program and your choices.
2. The server checks the address, origin, session and every field, then starts a background job and answers at once.
3. The job runs the original, then each fix. The page asks how it is going every 0.6 seconds.
4. The result is saved in `results/runs/`.

## Putting a fix in

1. The fix must have held up in this test.
2. The file must be exactly what was tested. If not, nothing is changed.
3. The old file is saved with the test. The new one is written beside it and swapped in, so a power cut can't leave half a file.
4. Undo works while the file is still what we put in. If you edited it since, it is left alone.

## When something goes wrong

| Problem | What you see |
| --- | --- |
| Docker is off | The button is disabled and points to Setup |
| The program doesn't crash on that text | The message sits next to that box, and your work is kept |
| The AI's limit is reached halfway | The fixes tested so far are kept and compared |
| The app was closed during a test | The test shows as Stopped |
| The app isn't running | "Start it again in your terminal" |
