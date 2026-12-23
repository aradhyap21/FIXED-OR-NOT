# Dependencies

Fewer is safer. The Python side has none.

## To run it

| What | Version | Why |
| --- | --- | --- |
| Python | 3.11 or newer | The server and tests. Standard library only |
| Node | 22 | Builds the page once |
| Docker | Any current version | The sealed container |
| `gcc:14` image | Pinned by content in `sandbox.py` | The compiler, about 1.4 GB |

## In the page

| Package | Why |
| --- | --- |
| `react`, `react-dom` | The screens |
| `lucide-react` | The one icon set |
| `@fontsource-variable/source-serif-4` | The serif type |
| `@fontsource/jetbrains-mono` | Code |

## Only to build and test

`vite`, `@vitejs/plugin-react`, `vite-plugin-singlefile`, `typescript`, `vitest`, React's type packages, and `pytest`.

Exact versions are in `web/package-lock.json`, and `npm ci` refuses anything else.

## Outside services

| Service | Used for | Without it |
| --- | --- | --- |
| NVIDIA API | Asking an AI for fixes | Test your own fixes and the examples |
| GitHub Pages | The public site | The app still works |

## Rules

- Prefer a few lines of our own to a small package.
- A new version waits 14 days, because most hijacked releases are found within days. Dependabot is set to do this.
- Read what changed before merging. The tests must pass.

## Update the compiler

```sh
docker pull gcc:14
docker inspect --format '{{index .RepoDigests 0}}' gcc:14
```

Put the part after `@` in `IMAGE` in `fakefix/sandbox.py`, run `python -m pytest`, then `python -m fakefix record-demos`. To try another image without editing the code, set `FFD_IMAGE`.
