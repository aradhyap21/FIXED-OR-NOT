# Architecture

```mermaid
flowchart LR
  subgraph Your computer
    P[Web page] -->|JSON, session cookie| S[server.py]
    S --> R[runs.py]
    R --> F[folder.py] --> C[(Your .c files)]
    R --> J[(results/runs)]
    R --> X[fixer.py] --> B[sandbox.py]
    B --> D[Docker container per program]
    R --> K[client.py]
  end
  K -->|Only if you ask the AI| N[Claude, or NVIDIA]
  R --> WR[web/runs.py] --> WF[web/folder.py] --> WA[(Your app's files)]
  WR --> WX[web/fixer.py] --> WB[web/sandbox.py] --> WD[App + attacker in one sealed box]
  G[GitHub Pages] -.->|Same page, recorded tests| V[Visitor]
```

## Parts

| File | Job | Rule |
| --- | --- | --- |
| `server.py` | Serves the page and the API | The only code that reads a request |
| `runs.py` | Runs one job at a time, saves it, applies and undoes | The only code that decides a file may change |
| `folder.py` | Reads and writes your programs | The only code that touches them |
| `fixer.py` | Tests each fix, compares, decides | Knows nothing about files or the web |
| `sandbox.py` | Compiles and runs C | The only code that runs it |
| `client.py` | Calls the AI within limits | The only code that holds the key. Claude by default, NVIDIA behind a switch |
| `start.py` | Checks this computer and prints the link | |
| `demos.py` | The example program and fixes | |
| `app.py`, `checks.py`, `bugs.py` | The practice set and the model comparison | |
| `web/runs.py` | Runs one app check, saves it, applies and undoes | The only web code that decides a file may change |
| `web/folder.py` | Reads and writes the app's files | The only web code that touches them |
| `web/fixer.py` | Baseline, tests each fix, compares, decides | Knows nothing about files or the web |
| `web/attack.py` | The two users that try to break in | Runs inside the sealed box, never here |
| `web/sandbox.py` | Builds and runs the app + attacker in one box | The only code that runs the app |
| `web/appmap.py` | Reads and checks an app's `fixed-or-not.json` | |
| `web/src` | The page. `api.ts` talks to the server, `run.ts` holds the words, `Form.tsx` and `RunPage.tsx` are the program screens, `AppCheck.tsx` is the app-check screens | |
| `site/src` | The separate page for the app check, opened with `start --site` and published at `/check/`. It uses `web/src/api.ts` and the same requests | Holds no rules of its own about what a fix may do |

## The API

All of it needs the session. Changes also need the header `X-Fixed-Or-Not: 1`.

| Request | Does |
| --- | --- |
| `GET /api/status` | Docker, key, limits and file names |
| `GET /api/files/{name}` | One program |
| `GET /api/runs`, `GET /api/runs/{id}` | Saved tests |
| `POST /api/runs` | Starts a test. Fields are in `NEW_RUN` in `server.py` |
| `POST /api/runs/{id}/stop`, `/apply`, `/undo` | Stops, applies `{"fix": 2}`, undoes |
| `DELETE /api/runs/{id}` | Forgets a test |

Errors look like `{"error": "…", "field": "crash"}`. The text can be shown to the person.

The app check adds a few more. Starting one takes only the fields in `NEW_WEB_RUN` in `server.py`.

| Request | Does |
| --- | --- |
| `GET /api/apps` | The apps in your apps folder, and whether each has a map |
| `GET /api/apps/{name}/map-prompt` | A prompt to paste into your own tool to write the map |
| `GET /api/webruns`, `GET /api/webruns/{id}` | Saved checks |
| `POST /api/webruns` | Starts a check. `source` is `scan`, `ai`, `you` or `example` |
| `POST /api/webruns/{id}/stop`, `/apply`, `/undo` | Stops, applies `{"fix": 2}`, undoes |
| `DELETE /api/webruns/{id}` | Forgets a check |

## How a program is tested

1. A container starts with no network and a read-only system. The compiler runs as one unprivileged user and the program as another, so a program can't change its own results.
2. The tries are your crashing text, your working text, extreme values, and random variations made from a fixed seed, so every fix gets the same ones.
3. Memory errors are caught by the compiler's sanitizers. A try that takes over 2 seconds counts as a hang.
4. The original runs twice. Tries where it disagrees with itself aren't used to judge a fix.
5. Results come back as a small archive. Only expected file names are accepted.

## Two builds of one page

The page is a single HTML file. On `localhost` it uses the API. Anywhere else it plays the tests recorded in `demos.json`. The public site therefore has no server and nothing to attack.

## Saved data

`results/runs/{id}.json` holds the program, fixes, results and the old file for Undo. The newest 50 are kept, and any test that can still be undone. `results/usage.json` counts AI calls. Neither is uploaded to Git.
