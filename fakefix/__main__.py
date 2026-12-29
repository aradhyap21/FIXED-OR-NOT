import argparse, json, shutil, subprocess, sys, webbrowser
from pathlib import Path
from . import app
from . import start as starter
from .bugs import load_bugs
from .client import Client, GuardrailError, load_key
from .sandbox import Docker, Local, SandboxError
from .secrets import scan_repo


def client():
    maker, limits, names = app.setup()
    return Client(load_key(app.ROOT, maker), limits, app.RESULTS, maker=maker), names


def doctor(args):
    good = True

    def line(ok, name, fix):
        nonlocal good
        good &= ok
        print(("ok    " if ok else "FIX   ") + name + ("" if ok else f"\n      {fix}"))

    line(shutil.which("docker") is not None and subprocess.run(["docker", "info"], capture_output=True).returncode == 0,
         "Docker is running", "Install Docker Desktop and start it.")
    git = lambda *a: subprocess.run(["git", "-C", str(app.ROOT), *a], capture_output=True, text=True)
    line(git("check-ignore", "-q", ".env").returncode == 0, "Git ignores .env", "Run: git init   (and keep .env in .gitignore)")
    line(git("config", "core.hooksPath").stdout.strip() == "scripts/hooks", "Commits are scanned for keys", "Run: git config core.hooksPath scripts/hooks")
    maker, _, _ = app.setup()
    why = ""
    try: load_key(app.ROOT, maker); key = True
    except GuardrailError as e: key, why = False, str(e)
    line(key, f"{maker.label} key is saved", why if not key else "")
    if key and args.online:
        c, names = client()
        found = app.match_models(names, c.models())
        line(bool(found), maker.label + " answers, models found: " + ", ".join(found), "Update the names in limits.toml.")
    return 0 if good else 1


def finish(d):
    app.save(app.WEB_DATA, d)
    print("\nResults are in the web app. Run: cd web && npm run dev")


def main():
    ap = argparse.ArgumentParser(prog="python -m fakefix", description="Finds, tests and applies fixes for C programs that crash.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start", help="open the app"); p.add_argument("--folder", type=Path, default=app.ROOT / "my-programs", help="where your C files are"); p.add_argument("--port", type=int, default=8777); p.add_argument("--no-browser", action="store_true", help="only print the link"); p.add_argument("--site", action="store_true", help="open the web-app check on its own page")
    sub.add_parser("record-demos", help="test the practice fixes and save them for the public site")
    p = sub.add_parser("doctor", help="check that everything is set up"); p.add_argument("--online", action="store_true", help="also contact the fix maker (uses 1 call)")
    p = sub.add_parser("sample", help="test the hand-written sample patches (no key needed)"); p.add_argument("--local", action="store_true", help="use this computer's gcc instead of Docker")
    sub.add_parser("pick-model", help="compare the free models on 3 bugs")
    p = sub.add_parser("run", help="ask a model for patches and test them"); p.add_argument("--model", action="append", required=True); p.add_argument("--attempts", type=int, default=3)
    p = sub.add_parser("merge-reviews", help="add your verdicts, exported from the web app"); p.add_argument("file")
    p = sub.add_parser("scan", help="look for keys in git"); p.add_argument("--staged", action="store_true")
    a = ap.parse_args()
    bugs = load_bugs()
    if a.cmd == "doctor": return doctor(a)
    if a.cmd == "start": return starter.start(a.folder, a.port, None if a.no_browser else webbrowser.open, starter.SITE if a.site else starter.PAGE)
    if a.cmd == "record-demos": starter.record_web_demo(); return starter.record_demos()
    if a.cmd == "scan":
        hits = scan_repo(app.ROOT, a.staged)
        print("\n".join(["Key found. Nothing was uploaded, but do not push.", *hits, "Remove it, and create a new key if it was ever committed."]) if hits else "No keys found.")
        return 1 if hits else 0
    if a.cmd == "sample":
        d = app.run_samples(bugs, Local() if a.local else Docker(), print)
        app.save(app.RESULTS / "sample.json", d); finish(d)
    elif a.cmd == "pick-model":
        c, names = client()
        found = app.match_models(names, c.models())
        d = app.run_models(c, found, 1, [b for b in bugs if b.id in app.PICK_BUGS], Docker(), app.RESULTS, print, "pick-model.json")
        print(f"\n{'model':44}{'real':>6}{'unsure':>8}{'fake':>6}{'broken':>8}{'seconds':>9}")
        for r in app.rank(d, found): print(f"{r['model']:44}{r['real']:>6}{r['unsure']:>8}{r['fake']:>6}{r['broken']:>8}{r['seconds']:>9}")
        print("\nThree bugs is a small test. If the top two are close, run both.")
    elif a.cmd == "run":
        c, _ = client()
        models = app.match_models(a.model, c.models())
        if len(models) != len(a.model): raise GuardrailError("The fix maker does not list that model. Check the name in limits.toml.")
        finish(app.run_models(c, models, a.attempts, bugs, Docker(), app.RESULTS, print))
    elif a.cmd == "merge-reviews":
        d = json.loads(app.WEB_DATA.read_text(encoding="utf-8"))
        n = app.merge_reviews(d, json.loads(Path(a.file).read_text(encoding="utf-8")))
        app.save(app.RESULTS / f"{d['source']}.json", d); finish(d)
        print(f"{n} reviews added.")
    return 0


try: sys.exit(main())
except (GuardrailError, SandboxError) as e: sys.exit(f"Stopped: {e}")
except KeyboardInterrupt: sys.exit("\nStopped. Finished patches are saved; run again to continue.")
