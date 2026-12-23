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
