"""Starts the app: checks what it needs, serves the page, and prints a one-time link."""
import shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
from . import app
from .client import Client, GuardrailError, load_key
from .demos import CODE, CRASH, DEMOS, WORKS
from .folder import Folder
from .runs import Runs
from .sandbox import IMAGE, Docker
from .server import App
from .web.folder import AppFolder
from .web.runs import WebRuns
from .web.sandbox import IMAGE as WEB_IMAGE, WebSandbox

PAGE = app.ROOT / "web" / "dist" / "index.html"
SITE = app.ROOT / "site" / "dist" / "index.html"  # the web-app check on its own, with its own look
DEMO_DATA = app.ROOT / "web" / "src" / "demos.json"
WEB_DEMO_DATA = app.ROOT / "web" / "src" / "webdemos.json"
SAMPLE_APP = app.ROOT / "fakefix" / "web" / "samples" / "notes"


def docker(*args):
    try: return subprocess.run(["docker", *args], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired): return False


def build_page(page):
    npm = shutil.which("npm")
    if not npm: raise GuardrailError("The web page isn’t built yet, and npm is missing. Install Node 22 from nodejs.org, then start again.")
    print("Building the web page. This happens once.")
    for step in (["ci"], ["run", "build"]):
        if subprocess.run([npm, *step], cwd=page.parent.parent).returncode: raise GuardrailError(f"npm {' '.join(step)} failed. The reason is above.")


class Status:
    """What the page needs to know about this computer. Asked often, so Docker is checked at most every 5 seconds."""
    def __init__(self, folder, appfolder=None): self.folder, self.appfolder, self.checked, self.docker = folder, appfolder, 0, "off"

    def __call__(self):
        if time.monotonic() - self.checked > 5 or not self.checked:
            self.docker = "missing" if not shutil.which("docker") else "off" if not docker("info") else "ready" if docker("image", "inspect", IMAGE) else "no-image"
            self.checked = time.monotonic()
        maker, limits, names = app.setup()
        try: load_key(app.ROOT, maker); key, why = True, None
        except GuardrailError as e: key, why = False, str(e)
        used = Client("", limits, app.RESULTS, maker=maker).used_today()
        return {"docker": self.docker, "ai": key, "ai_problem": why, "used": used, "limit": limits.requests_per_day,
                "model": names[0] if names else "", "maker": maker.label,
                "folder": str(self.folder.path), "files": self.folder.names(),
                "apps_folder": str(self.appfolder.path) if self.appfolder else "",
                "apps": self.appfolder.apps() if self.appfolder else []}


def connect_ai():
    """One client for the whole session, so the limits per minute hold across tests. The model list is asked for once."""
    kept = {}

    def ai():
        maker, limits, names = app.setup()
        key = load_key(app.ROOT, maker)
        if kept.get("key") != key:
            client = Client(key, limits, app.RESULTS, maker=maker)
            found = app.match_models(names, client.models())
            if not found: raise GuardrailError(f"{maker.label} offers none of the models in limits.toml. Update the names there.")
            kept.update(key=key, client=client, model=found[0])
        return kept["client"], kept["model"]
    return ai


def start(where, port, open_browser, page=PAGE):
    if sys.platform != "win32" and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(line_buffering=True)
    if not page.exists(): build_page(page)
    where.mkdir(parents=True, exist_ok=True)
    folder = Folder(where)
    if not any(folder.path.iterdir()): shutil.copy(app.ROOT / "programs" / "price.c", folder.path)
    apps_dir = app.ROOT / "my-apps"
    appfolder = AppFolder(seed_apps(apps_dir))
    status = Status(folder, appfolder)
    ai = connect_ai()
    state = status()["docker"]
    if state in ("missing", "off"): print("Docker isn’t running. You can look around, but tests need it: docker.com/products/docker-desktop")
    elif state == "no-image":
        print("Downloading the test box, about 1.4 GB in all. This happens once.")
        subprocess.run(["docker", "pull", IMAGE])
        subprocess.run(["docker", "pull", WEB_IMAGE])
        status.checked = 0
    runs = Runs(app.RESULTS / "runs", folder, Docker, ai)
    webruns = WebRuns(app.RESULTS / "webruns", appfolder, WebSandbox, ai)
    try: web = App(page.read_text(encoding="utf-8"), runs, folder, status, port, webruns=webruns, appfolder=appfolder)
    except OSError: raise GuardrailError(f"Port {port} is in use. Is the app already open? Or try: python -m fakefix start --port {port + 1}") from None
    link = web.new_link()
    print(f"\nFixed or Not is running.\n  Your C files: {folder.path}\n  Your apps:    {appfolder.path}\nOpen this link. It works once:\n\n  {link}\n\nPress Enter for a new link, or Ctrl+C to stop.")
    if open_browser: open_browser(link)
    threading.Thread(target=web.http.serve_forever, daemon=True).start()
    try:
        while True:
            if not sys.stdin.readline(): time.sleep(3600)  # no terminal attached
            else: print(f"\n  {web.new_link()}\n")
    except KeyboardInterrupt:
        if runs.live: runs.stop(runs.live["id"])
        if webruns.live: webruns.stop(webruns.live["id"])
        web.http.shutdown()
        print("\nStopped.")
    return 0


def seed_apps(apps_dir):
    """Put a copy of the sample app in the apps folder the first time, so there is something to check."""
    apps_dir.mkdir(parents=True, exist_ok=True)
    dest = apps_dir / "sample-notes"
    if not dest.exists():
        dest.mkdir()
        for name in ("app.py", "fixed-or-not.json"):
            shutil.copy(SAMPLE_APP / name, dest / name)
    return apps_dir


def record_web_demo():
    """Records one example web check for the public site, which can't run Docker itself.

    Each run plants its own random markers so finding one proves real access. In a saved
    recording the markers only need to read clearly, so their random tails become "demo".
    This touches the recording alone, never a real run.
    """
    import json, re
    from .web.runs import WebRuns
    runs = WebRuns(tempfile.mkdtemp(), None, WebSandbox)
    id = runs.start(app=None, example=True)
    while (run := runs.view(id))["state"] == "working": time.sleep(0.3)
    if run["state"] != "done": raise GuardrailError(f"The web demo failed: {run.get('error')}")
    text = json.dumps({"notes": run | {"id": "notes", "created": ""}}, indent=1)
    text = re.sub(r"pw-[0-9a-f]{16}\b", "(hidden)", text)  # a password reads as hidden, never a value
    text = re.sub(r"-[0-9a-f]{16}\b", "-demo", text)  # other markers read plainly, not random-looking
    text = re.sub(r'(token\\+": \\+")[\w-]{24,}', r"\1(random)", text)  # nor does a sign-in
    WEB_DEMO_DATA.parent.mkdir(parents=True, exist_ok=True)
    WEB_DEMO_DATA.write_text(text, encoding="utf-8")
    print("web demo:", run["decision"]["kind"])


def record_demos():
    """The public site can't run code, so it shows these recorded runs."""
    out = {}
    for name in DEMOS:
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "programs"; folder.mkdir()
            (folder / "price.c").write_text(CODE, encoding="utf-8")
            runs = Runs(Path(d) / "runs", Folder(folder), Docker)
            id = runs.start(kind="find", file="price.c", code=CODE, crash=CRASH, works=WORKS, fix=None, ai=0, practice=name, auto=False, after=None)
            while (run := runs.view(id))["state"] == "working": time.sleep(.2)
            if run["state"] != "done": raise GuardrailError(f"The {name} demo failed: {run['error']}")
            out[name] = run | {"id": name, "created": ""}
            print(name, run["decision"]["kind"])
    app.save(DEMO_DATA, out)
    return 0
