# Mental model

## In one line

Don't argue about which fix is right. Try them all on copies, and watch.

## The picture

Think of a crash-test hall. You have one car that breaks. You build copies, change each one differently, and drive every copy into the same 260 walls. Your real car stays in the garage until one copy has earned its place.

- **The copy** is a sealed container. It can be wrecked safely.
- **The walls** are the tries: what crashed the program, what works, and variations of both.
- **The original** is the ruler. Where it worked before, a fix must give the same answer.
- **A dot** is one try. The same place is always the same try, so two fixes can be compared by eye.

## Three things a result can mean

| Result | Means | Doesn't mean |
| --- | --- | --- |
| Held up | No crash and no changed answer in any try | It is proven correct |
| Changed | The crash is gone, but something that worked is different | It is always wrong |
| Crashed | The bug is still reachable | The fix is useless |

## Why agreement matters

Where the original crashed, nobody knows the right answer. The tests can't tell us either. If someone types `-20` for an item number, is it "no such item" or the first item?

- If different fixes give the same answer everywhere, that is a good sign, and the app can choose.
- If they differ, it is a question about what you want. Only you can answer it.
- If only one passed, nothing backs it up, so you look first.

Agreement is a hint, not proof. Two fixes from one AI can share a mistake.

## Who does what

| Part | Does | Never does |
| --- | --- | --- |
| AI | Suggests fixes | Runs, judges or applies them |
| Tests | Decide what holds up | Guess what you want |
| You | Settle what the tests can't | Have to trust us: every try and change is shown |

## The same idea for a web app

A crashing C program and a leaky web app are the same problem: is it really fixed? So the web check works the same way, with the walls swapped for break-ins.

- **The copy** is still a sealed box, but now the app and two made-up users (Ann and Ben) run inside it together, with no internet.
- **The walls** are the break-ins: Ben opening Ann's note, a stranger reading data with no sign-in, an admin page left open, a secret sitting in the code. A random marker in Ann's data proves a break-in really went through.
- **Held up** means every break-in that worked before was tried again and is closed, nothing that was safe has opened, and Ann can still use her own notes.
- **Not tried** means we couldn't tell, for example because Ann couldn't use that page either. It is never counted as safe.
- **Agreement** still decides: two different fixes that both close every hole are strong evidence, so one can go in on its own. One fix alone, you read first.

The app stays in its folder, untouched, until a fix has earned its place. The AI writes the fixes; the break-ins judge them.
