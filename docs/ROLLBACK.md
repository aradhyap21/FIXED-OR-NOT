# Rollback

## A fix in your program

**In the app:** History, open the test, Undo.

**If you edited the file since,** Undo leaves it alone. The old version is still in the saved test. Open `results/runs/`, find the newest file that names your program, and run this with its id:

```sh
python -c "import json,base64,sys; print(base64.b64decode(json.load(open(f'results/runs/{sys.argv[1]}.json'))['_old']).decode())" ID > old.c
```

Deleting a test in History deletes this copy too.

## The website

The site is rebuilt from `main`, so going back means undoing the change there.

1. On GitHub, open the merged pull request and choose **Revert**.
2. Merge the new pull request. Tests run, then the site updates in a few minutes.
3. Open the site and play a recording.

In a hurry: open **Actions**, pick the last good run of "Test and publish", and choose **Re-run all jobs**. That publishes the older version again. Still revert afterwards, or the next merge brings the problem back.

## The app on your computer

```sh
git log --oneline                          # find the last good version
git switch --detach VERSION
cd web && npm ci && npm run build && cd ..
python -m fakefix start
```

`git switch main` returns to the newest. Your programs, saved tests and `.env` aren't touched. If saved tests from a newer version won't open, move `results/runs/` away.

## A leaked key

1. Delete the key on [build.nvidia.com](https://build.nvidia.com) at once. Removing it from the code isn't enough.
2. Create a new one and put it in `.env`.
3. Run `python -m fakefix scan`.

## Stop everything

Create an empty file named `results/STOP` to block all AI calls. Press Ctrl+C in the terminal to stop the app.
