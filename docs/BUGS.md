# Bugs

## Known

| Bug | Effect | Plan |
| --- | --- | --- |
| Stopping a test while the AI is thinking doesn't cancel the call | The answer is thrown away but still counts towards the daily limit | Accept. The call can't be taken back |
| A `localhost` page can't be told apart from the app by address | Opening the public build on your own `localhost` says the app isn't running | Accept. It only affects developers |
| Files are only read again when you choose them | If you edit a file while the form is open, the test is refused until you choose it again | Accept. The message says what to do |
| Not tried with a real screen reader | Automatic checks pass, but people may still hit problems | Test with NVDA and VoiceOver |
| Not tried on Windows or a Mac | Built and tested on Linux | Test both. See the [roadmap](ROADMAP.md) |

## Fixed

| Found | Bug | Fix | Test |
| --- | --- | --- | --- |
| 30 Dec 2026 | A fix that locked everyone out, or made the app stop, counted as closing every hole and could be put in | Ann must still be able to sign in and open, list and delete her own note. A break-in that couldn't be tried again is not closed | `test_web_sandbox.py`, `test_web_fixer.py` |
| 30 Dec 2026 | An app being checked could replace the attack script in the box and fake its result | The app and the attacker run as different users, and only the box itself can write the result | `test_an_app_cannot_change_its_own_result` |
| 30 Dec 2026 | A wrong address in the map, or no answer at all, read as "safe" | Ann tries each address first. If she can't use it, the break-in is shown as "not tried" | `test_web_attack.py` |
| 30 Dec 2026 | The sample app's sign-ins could be guessed (`tok-1`, `tok-2`), no break-in tried it, and both example fixes left it open | Ben now guesses sign-ins, and both fixes use random ones | `test_counting_sign_ins_are_guessed`, `test_web_attack.py` |
| 29 Dec 2026 | Two fixes that differed only in a comment counted as two fixes that agree, so a fix with nothing to back it up could be put in by itself | Comments and layout are left out before fixes are compared, for apps and for C programs. If unsure, they count as one, and you decide. The recorded example now has two fixes that work in different ways | `test_web_fixer.py`, `test_fixer.py` |
| 29 Dec 2026 | An app map with no `resources` listed made the check crash while reading it | The map reader now fills in an empty list instead of reading a key that isn't there | `test_web_runs.py` |
| 23 Dec 2026 | A tested program could write to its own result files and fake a pass | Programs run as a different user from the compiler and can't reach the results | `test_sandbox.py` |
| 23 Dec 2026 | Two tests saved in the same second could be sorted wrongly, so the newest was forgotten | Times are saved to the millisecond | `test_old_runs_are_forgotten_but_not_ones_that_can_be_undone` |
| 23 Dec 2026 | Practice buttons and tabs could wrap or overflow at 320 px | New layout, checked at 320, 390 and 1280 px | Browser check in [CHECKLIST.md](CHECKLIST.md) |
| 23 Dec 2026 | One practice fake passed unless a hand-picked value was tried | Extreme values run on every program | `test_checks.py` |

## Report one

[Open an issue](https://github.com/aradhyap21/FIXED-OR-NOT/issues) with what you did, what happened and what you expected. Remove anything private from the program first. For security problems, see [SECURITY.md](../SECURITY.md).
