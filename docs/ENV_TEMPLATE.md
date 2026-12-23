# Environment template

The app works without any settings. Only the AI needs a key.

## Set up the key

```sh
cp .env.example .env
```

Then put your key after the equals sign:

```sh
NVIDIA_API_KEY=
```

Get one for free at [build.nvidia.com](https://build.nvidia.com). Check it with `python -m fakefix doctor --online`.

## All settings

| Name | Needed | What it is |
| --- | --- | --- |
| `NVIDIA_API_KEY` | Only for the AI | Starts with `nvapi-`. Read from the environment first, then from `.env` |
| `FFD_IMAGE` | No | Another compiler image, for testing an update. Set it in the terminal, not in `.env` |

Call limits and model names are in `limits.toml`. The folder and port are options of `python -m fakefix start`.

## Rules for the key

- Only in `.env`. Never in the page, a chat, an issue or a commit.
- `.env` is ignored by Git, and the app refuses to use it if that ever changes.
- One key per person. Delete it on NVIDIA's site when you stop using the app.
- If it leaks, follow [ROLLBACK.md](ROLLBACK.md#a-leaked-key).
