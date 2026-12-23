# Security

The app runs untrusted programs, holds an API key and can change your files. This page says what protects each, and what doesn't.

**Report a problem** through [a private report on GitHub](https://github.com/aradhyap21/FIXED-OR-NOT/security/advisories/new). Please don't open a public issue. If that page isn't available, open an issue that only asks for a private contact.

## What we protect

| Thing | From | How |
| --- | --- | --- |
| Your computer | A program or fix that attacks it | Sealed container |
| Your files | Bad fixes, other websites | One folder, `.c` files only, tested fixes only, with Undo |
| Your API key | Leaks | Read from `.env`, sent to one address, never to the page |
| Your code | Being sent out | Stays here unless you ask the AI |

## The checklist

"Test" names the automatic test that covers it. "Doesn't apply" means the app has no such part, which is safer than protecting one.

| Risk | What we do | Test |
| --- | --- | --- |
| SQL injection | Doesn't apply. There is no database. Tests are saved as JSON files named by random ids | `test_paths_cannot_wander` |
| Cross-site scripting | React shows all text as text, and no HTML is ever inserted. The page's content policy only allows the exact scripts it was built with | `test_only_the_scripts_built_into_the_page_may_run` |
| Cross-site request forgery | Strict same-site cookie, a check on where the request came from, a required custom header, and JSON only | `test_another_website_cannot_use_the_session` |
| Server-side request forgery | No request can name an address. The server only calls NVIDIA's fixed address and refuses redirects | `test_client.py` |
| Misconfigured CORS | No other site is ever allowed. The server sends no CORS headers | `test_no_answer_ever_opens_the_door_to_other_sites` |
| Remote code execution | Running code is the point, so it runs in a container: no network, read-only system, no privileges, one unprivileged user, capped memory, processes, time and output. No shell command is built from a request | `test_sandbox.py` |
| Prompt injection | Your program is fenced with a random marker and labelled as data. The AI has no tools, so the worst it can return is a bad fix, which then has to pass the tests | `test_orders_hidden_in_a_program_stay_inside_the_fence` |
| Session hijacking | Random 256-bit session, hidden from scripts, kept only as a hash, ends after 12 hours or when the app stops. The sign-in link works once | `test_a_link_works_once_and_makes_a_locked_down_cookie` |
| Exposed API | Listens only on this computer, and refuses requests that arrive under another name | `test_it_only_listens_on_this_computer` |
| Unauthenticated endpoints | Every address needs the session except the sign-in link itself | `test_nothing_works_before_signing_in` |
| Mass assignment | Only listed fields are accepted. Any extra one is an error | `test_anything_unexpected_is_refused` |
| Unverified webhooks | Doesn't apply. There are none | |
| Public storage buckets | Doesn't apply. There is no cloud storage. Saved tests are readable only by you | `test_saved_runs_are_private_and_hide_the_backup` |
| No input validation | Type, length and allowed values are checked for every field, and the whole request is limited to 160 KB | `test_anything_unexpected_is_refused` |
| No file upload validation | The server takes no uploads. Opening a file in the page checks that it ends in `.c`, is under 40 KB and is plain text, and the server checks the text again | `test_names_that_lead_elsewhere_are_refused` |
| Excessive AI permission | The AI can only return text. It can't run, choose or apply anything. "Put it in for me" is off by default and needs two different fixes that agree | `test_auto_apply_is_off_unless_asked_for` |
| Privilege escalation | Containers lose every privilege they don't need and can't gain new ones. Links and paths can't lead outside your folder | `test_links_are_refused`, `test_sandbox.py` |
| Authentication bypass | One gate runs before every address. Guessed, reused and expired sessions are refused | `test_a_made_up_or_expired_session_is_refused` |

Also: 60 changes a minute at most, one test at a time, no details in error messages, pinned packages, pinned compiler, pinned build actions, and a scan for keys before every commit and release.

## What this doesn't protect against

- **Other programs running as you.** They can already read your files, including `.env` and saved tests.
- **Other apps on `localhost`.** Browsers share cookies between ports on one computer, so a hostile local server you open could receive the session cookie. Only run local servers you trust.
- **A flaw in Docker or the system kernel.** A container is a strong wall, not a perfect one. Keep Docker updated.
- **A clever bad fix.** One that misbehaves only on something we didn't try will pass. Two fixes from the same AI can share a mistake. Read the change.
- **What NVIDIA does with a program you send.** Read its terms. The app refuses to send text that looks like a key, but it can't recognise every secret.
- **Putting it on the internet.** It has no accounts and no encryption, because it never leaves your computer. Don't publish its port.
