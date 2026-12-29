# Working on Fixed or Not

Tests several fixes for a crashing C program on sealed copies, compares them, and applies one only when that is safe. Read [docs/MENTAL_MODEL.md](docs/MENTAL_MODEL.md) first.

## Commands

```sh
python -m fakefix start              # the app
python -m fakefix start --site       # the web-app check on its own page, from site/
python -m fakefix record-demos       # after changing the engine or demos.py; updates web/src/demos.json
python -m fakefix sample             # after changing bugs/ or checks.py; updates web/src/results.json
python -m pytest -q tests/test_server.py   # one file; the whole suite takes minutes
cd web && npm test && npm run build  # and the same in site/; the server reads dist, so build before looking
```

## Where things are

`fakefix/fixer.py` tests and decides. `runs.py` does jobs and changes files. `folder.py` is the only code that touches the person's files. `server.py` is the only code that talks to the browser. `client.py` is the only code that touches the key. `sandbox.py` is the only code that runs C. `app.py`, `checks.py` and `bugs.py` are the older practice set and model comparison. In `web/src`, `run.ts` holds the words for each result. `site/` is the separate page for the web-app check. It shares `web/src/api.ts` and the recording, and `site/src/words.ts` holds its words.

## Never

- Run code from a person or an AI outside `Docker`. `Local` is for our own samples and tests.
- Let an AI answer decide, apply, or reach a tool. It returns text. Our tests judge it.
- Apply a fix that did not hold up, or a file that changed since the test.
- Turn "Put it in for me" on by default.
- Add an address the server or client can call, a CORS header, or `unsafe-inline`.
- Accept a request field that isn't in `NEW_RUN`.
- Print, log or commit a key. Don't open `.env`.
- Skip or weaken a test to make it pass.

## Style

- Python uses only the standard library. Ask before adding any package. New ones must be at least 14 days old.
- Words a 15-year-old knows: fix, try, crash. Never patch, input, fuzzing or verdict in the main flow.
- Say what was found, not more. Passing is "strong evidence, not proof".
- Screens follow [docs/DESIGN.md](docs/DESIGN.md): serif type, left aligned, one-line titles, one card, lucide icons, no gradients. `site/` keeps these rules but has its own colours and pictures, listed there.
- Record a fixed bug in [docs/BUGS.md](docs/BUGS.md) and a choice in [docs/DECISIONS.md](docs/DECISIONS.md).
