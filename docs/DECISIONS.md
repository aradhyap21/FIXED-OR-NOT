# Decisions

## The app

| Decision | Why | Cost |
| --- | --- | --- |
| Try fixes on copies and compare them | Arguing from the code is slow. Watching is fast, and your file stays safe | Each fix takes a few seconds |
| The original program is the reference | Nobody has to write down the right answers | It can't notice an answer that was already wrong |
| Apply by itself only when two different fixes agree | Where the program used to crash, agreement is the only hint of the right answer | It often asks instead |
| "Put it in for me" is off by default | Changing someone's file is their choice, each time | One more click |
| When fixes disagree, suggest neither | The tests can't know what you want. A default would hide that | You have to think |
| Run on your own computer, not on a server | Your code stays with you, and there is no public machine running strangers' programs | You need Python, Node and Docker |
| A one-time link instead of a password | Nothing to remember or steal later | A new browser needs a new link |
| Only Python's standard library | Nothing to install or hijack | A little more code for the server |
| Files instead of a database | One person and 50 tests don't need one | No search |
| The AI is told how fixes failed, not on which try | Otherwise it could fit its fix to our tests | Its next attempt has less to go on |
| Refuse to test without Docker | Running unknown code directly is never worth it | No Docker, no tests |
| The public site plays recordings | It can't run code safely | Visitors can't test their own |
| One serif typeface and one icon set | Calm and consistent, and easy to read | Less variety |

## The web-app check

| Decision | Why | Cost |
| --- | --- | --- |
| Two made-up users attack a sealed copy of the app | The only honest way to know a hole is real is to go through it, so a user reads another user's data for real, with a secret marker to prove it | We have to drive the app like a user, which needs a small map of it |
| The app and the attacker run in one box with no internet | Every try stays on `127.0.0.1` inside the box, so nothing can reach out and installing packages can't phone home | Only apps that need no network to start can be checked |
| Each fix gets its own fresh copy, then every attack runs again | A fix that closes one hole can open another, so we re-run all of them and watch what the first crash did to the rest | Slower than testing once |
| Put a fix in only when two different fixes agree, else ask | One fix could be wrong in a way we can't see; two that agree are strong evidence. If only one holds, a person reads it | Needs at least two fixes to act on its own. Fixes that differ only in comments or layout count as one. For apps, "agree" means both closed every hole: their other answers aren't compared yet |
| Being kept out only counts where Ann gets in | A closed door proves nothing if it is closed to everyone, or if the address is wrong. Ann tries her own account first, and a break-in we couldn't try is shown as "not tried", never as safe | Some checks now say "not tried" where they used to look finished |
| A fix that stops Ann from using her own notes doesn't hold | Locking everyone out closes every hole and ruins the app | We only check signing in and one kind of note, not the rest of the app |
| The app and the attacker are different users in the box | An app could otherwise replace the attack or write its own result | The box starts with the three rights it needs to switch users, and the app gets none of them |
| Claude writes the fixes now, with a switch to change later | Claude is set up and strong at this; the one place a model is named is behind a switch, so moving to another is a setting, not a rewrite | One provider's quirks to handle first |
| The model only ever returns text; our attacks judge it | A model could be talked into a bad fix, so its answer never decides or reaches a tool | The model can't be trusted to grade itself, which is the point |
| An app's map lives in a small `fixed-or-not.json` in its folder | It's read once and checked, and the person can write it by hand or paste a prompt into their own tool | One file to add per app |
| Python sample app, Node support later | The sample runs with only Python's standard library, so the whole check runs with nothing to install | Node apps wait |

## The practice game and checks

| Decision | Why | Cost |
| --- | --- | --- |
| Hide the tool's suggestion until the reviewer decides | Seeing it first would sway them, and agreement would mean nothing | One extra step |
| Show each input as a dot, always in the same place | A fake fix is visible before reading any code, and patches can be compared by eye | Bigger results file |
| Ask "Fixed or not fixed?", with two buttons | Three verdicts made people learn terms. The tests already know whether the first crash stopped, so the app works out the third | A reviewer can't overrule that detail |
| Hide the code behind one link | Most people can judge from the dots. Programmers still have it | One extra click for experts |
| Mix the order, clear cases first | In the first versions, patch 1 was always the real fix | Fixes for one bug are no longer side by side |
| Add "The tool wasn't sure" as a result | A safe patch can still change behaviour. A forced answer would be false confidence | Less automatic |
| Eight small bugs before real ones | Known answers let us test the judge itself | Results don't transfer to real products |
| Ask the model for the whole program, not a diff | Models often get diff line numbers wrong, which would measure formatting instead of fixing | Works only for small files |
| Give the model the crash report, but not the similar inputs or the developer fix | The deeper checks would mean nothing if the model could see them | None |
| Reject patches that switch off the crash detector | It is the easiest way to cheat | A rare honest use is also rejected |
| Same 260 or so inputs for every patch | Fair comparison between patches | A lucky patch could pass all of them |
| Pick the model on three bugs that are also in the full run | Saves calls | Slightly flatters the chosen model |
| Static game | Free, simple and safe | Reviews move by file |

## The separate page

| Decision | Why | Cost |
| --- | --- | --- |
| The web-app check gets its own frontend in `site/`, apart from the practice game | People who want to check an app shouldn't have to walk through a game about C programs | Two pages to build and test |
| Every break-in is a door | Open or shut can be seen without knowing any security words, and the same eleven doors can be compared before and after a fix | A long list of break-ins needs several rows of doors |
| It shares `api.ts` and the recording with `web/` | One description of the server, so the two can't drift apart | A change there must pass both sets of tests |
| `start --site` serves it at the same address | No new address for the server, and the same sign-in and rules | One page at a time |
