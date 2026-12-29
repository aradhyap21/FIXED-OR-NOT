# Fixed or Not

Your C program crashes. Fixed or Not tries several fixes on safe copies, compares them, and shows you which one works.

[See it on the website](https://aradhyap21.github.io/FIXED-OR-NOT/). The site plays recorded tests. To test your own programs, run the app on your computer.

## Start

You need [Python 3.11 or newer](https://www.python.org/downloads/), [Node 22](https://nodejs.org/) and [Docker](https://www.docker.com/products/docker-desktop/). Start Docker first.

```sh
git clone https://github.com/aradhyap21/FIXED-OR-NOT
cd FIXED-OR-NOT
python -m fakefix start
```

The terminal prints a private link that works once. The first start downloads a compiler of about 1.4 GB.

To check a web app instead, add `--site` to the last command. It opens on a page of its own, from `site/`.

Put your `.c` files in `my-programs/`, or use another folder with `--folder path`. A sample, `price.c`, is there to begin with.

## What it does

1. **Copy.** Each fix gets its own copy, in a sealed container with no internet and no access to your files.
2. **Try.** It types about 260 things into each copy: what crashed it, what works, and many variations.
3. **Choose.** The original program is the reference. A fix must stop the crash and keep every answer that was right.

| What happened | What you get |
| --- | --- |
| Two or more different fixes pass and always agree | The smallest one is suggested. If you turned on "Put it in for me", it goes into your file, with Undo |
| Fixes pass but disagree | You choose the answer you want |
| Only one passes | You read it and decide |
| None pass | Your file is left alone |

Fixes can come from an AI, from you, or from the built-in examples. You can also check a single fix, or practice on 24 fixes with known answers.

## Ask an AI

Optional. Get a free key at [build.nvidia.com](https://build.nvidia.com), copy `.env.example` to `.env`, and put the key after `NVIDIA_API_KEY=`. Never paste it anywhere else. Asking the AI sends that program to NVIDIA. More in [ENV_TEMPLATE](docs/ENV_TEMPLATE.md).

## Limits

- One C file at a time, up to 40 KB, that reads typed text and prints an answer.
- Passing every try is strong evidence, not proof. Read the change before you rely on it.
- The examples and practice fixes were written by hand. No real AI model has been tested with this app yet.
- It is for one person on one computer. Don't put it on a public server.

## Work on it

```sh
git config core.hooksPath scripts/hooks   # blocks commits that contain a key
python -m pytest                          # needs gcc; the sandbox tests also need Docker
cd web && npm ci && npm test && npm run build
```

Other commands: `python -m fakefix --help`. They test AI models on eight known bugs.

## Documents

| To | Read |
| --- | --- |
| Understand the idea | [Mental model](docs/MENTAL_MODEL.md), [flow](docs/FLOW.md), [case study](docs/CASE_STUDY.md) |
| Understand the code | [Architecture](docs/ARCHITECTURE.md), [constraints](docs/CONSTRAINTS.md), [decisions](docs/DECISIONS.md), [dependencies](docs/DEPENDENCIES.md) |
| Keep it safe | [Security](SECURITY.md), [environment](docs/ENV_TEMPLATE.md) |
| Release and repair | [Checklist](docs/CHECKLIST.md), [rollback](docs/ROLLBACK.md), [bugs](docs/BUGS.md) |
| Plan | [PRD](docs/PRD.md), [requirements](docs/REQUIREMENTS.md), [roadmap](docs/ROADMAP.md), [design](docs/DESIGN.md), [research](docs/RESEARCH.md) |
