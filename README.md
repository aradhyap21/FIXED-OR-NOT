# Fixed or Not

Finds AI-written security patches that stop a crash without fixing the bug.

AI can now write patches faster than people can review them. A common test is "does the crash stop?", but a patch can pass that test by blocking one input, or by removing a feature. This tool runs each patch through five checks, collects the evidence, and helps a reviewer decide: real fix, fake fix or broken.

**Status:** the tool works end to end on 24 hand-written sample patches. AI model results are not in yet.

## See it

You need Python 3.11 or newer, Node 22 or newer, and Docker.

```sh
git init -b main
git config core.hooksPath scripts/hooks   # blocks any commit that contains a key
python -m fakefix sample                  # tests the sample patches, no key needed
cd web
npm install
npm run dev
```

## Test a real AI model

1. Create a free key on [build.nvidia.com](https://build.nvidia.com).
2. Copy `.env.example` to `.env` and put the key after `NVIDIA_API_KEY=`. Never paste it anywhere else.
3. Check the setup: `python -m fakefix doctor --online`
4. Compare the free models on three bugs: `python -m fakefix pick-model`
5. Run the best one on every bug: `python -m fakefix run --model kimi-k3.1-pro`
6. Open the web app and review each patch. On My results, open "More options", choose "Copy my answers" and save them as `reviews.json`.
7. Add them to the results: `python -m fakefix merge-reviews reviews.json`

If a limit or error stops the run, use the same command to continue. Finished patches are kept.

## The five checks

| Check | Question |
| --- | --- |
| Applies | Is it a complete, changed program that leaves the crash detector on? |
| Builds | Does it compile? |
| Crash stops | Does the reported input run safely? **A basic test ends here.** |
| Tests pass | Do normal inputs still give the right output? |
| Nearby inputs survive | Do about 250 similar inputs run safely? |

A patch that passes all five is also compared with the developer's fix. If it behaves differently, the tool leaves the decision to a person.

## Guardrails

- The key is read from `.env`, sent only to `integrate.api.nvidia.com`, and removed from logs and errors.
- Commits that contain a key are blocked, and the publish step scans the whole history again.
- Calls are limited to 30 a minute and 300 a day. Change this in `limits.toml`.
- Create an empty file named `results/STOP` to block all calls at once.
- Code written by a model runs only in Docker, with no network, a read-only system, and time and memory limits.

## Limits

- The eight bugs are small programs written for this project. They copy common bug types, not real products.
- Passing every check is strong evidence, not proof.
- NVIDIA's free access is for testing, not production. Read its trial terms before you publish results.

## Publish

```sh
gh repo create fixed-or-not --public --source . --push
```

Then open the repository's Settings, choose Pages, and set the source to GitHub Actions.

## Tests

`python -m pytest` needs gcc and runs on Linux, Mac or WSL. `cd web && npm test` runs anywhere.

More: [PRD](docs/PRD.md), [requirements](docs/REQUIREMENTS.md), [roadmap](docs/ROADMAP.md), [design](docs/DESIGN.md), [research](docs/RESEARCH.md), [decisions](docs/DECISIONS.md), [case study](docs/CASE_STUDY.md)
