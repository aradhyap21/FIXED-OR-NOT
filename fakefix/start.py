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

PAGE = app.ROOT / "web" / "dist" / "index.html"
DEMO_DATA = app.ROOT / "web" / "src" / "demos.json"


def docker(*args):
    try: return subprocess.run(["docker", *args], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired): return False


def build_page():
    npm = shutil.which("npm")
    if not npm: raise GuardrailError("The web page isn’t built yet, and npm is missing. Install Node 22 from nodejs.org, then start again.")
    print("Building the web page. This happens once.")
    for step in (["ci"], ["run", "build"]):
        if subprocess.run([npm, *step], cwd=PAGE.parent.parent).returncode: raise GuardrailError(f"npm {' '.join(step)} failed. The reason is above.")


class Status:
    """What the page needs to know about this computer. Asked often, so Docker is checked at most every 5 seconds."""
    def __init__(self, folder): self.folder, self.checked, self.docker = folder, 0, "off"

    def __call__(self):
        if time.monotonic() - self.checked > 5 or not self.checked:
            self.docker = "missing" if not shutil.which("docker") else "off" if not docker("info") else "ready" if docker("image", "inspect", IMAGE) else "no-image"
            self.checked = time.monotonic()
        limits, names = app.load_limits()
        try: load_key(app.ROOT); key, why = True, None
        except GuardrailError as e: key, why = False, str(e)
        used = Client("", limits, app.RESULTS).used_today()
        return {"docker": self.docker, "ai": key, "ai_problem": why, "used": used, "limit": limits.requests_per_day, "model": names[0],
                "folder": str(self.folder.path), "files": self.folder.names()}


def connect_ai():
    """One client for the whole session, so the limits per minute hold across tests. The model list is asked for once."""
    kept = {}

    def ai():
        limits, names = app.load_limits()
        key = load_key(app.ROOT)
        if kept.get("key") != key:
            client = Client(key, limits, app.RESULTS)
            found = app.match_models(names, client.models())
            if not found: raise GuardrailError("NVIDIA offers none of the models in limits.toml. Update the names there.")
            kept.update(key=key, client=client, model=found[0])
        return kept["client"], kept["model"]
    return ai


def start(where, port, open_browser):
    if sys.platform != "win32" and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(line_buffering=True)
    if not PAGE.exists(): build_page()
    where.mkdir(parents=True, exist_ok=True)
    folder = Folder(where)
    if not any(folder.path.iterdir()): shutil.copy(app.ROOT / "programs" / "price.c", folder.path)
    status = Status(folder)
    state = status()["docker"]
    if state in ("missing", "off"): print("Docker isn’t running. You can look around, but tests need it: docker.com/products/docker-desktop")
    elif state == "no-image":
        print("Downloading the test compiler, about 1.4 GB. This happens once.")
        subprocess.run(["docker", "pull", IMAGE])
        status.checked = 0
    runs = Runs(app.RESULTS / "runs", folder, Docker, connect_ai())
    try: web = App(PAGE.read_text(encoding="utf-8"), runs, folder, status, port)
    except OSError: raise GuardrailError(f"Port {port} is in use. Is the app already open? Or try: python -m fakefix start --port {port + 1}") from None
    link = web.new_link()
    print(f"\nFixed or Not is running. Your C files: {folder.path}\nOpen this link. It works once:\n\n  {link}\n\nPress Enter for a new link, or Ctrl+C to stop.")
    if open_browser: open_browser(link)
    threading.Thread(target=web.http.serve_forever, daemon=True).start()
    try:
        while True:
            if not sys.stdin.readline(): time.sleep(3600)  # no terminal attached
            else: print(f"\n  {web.new_link()}\n")
    except KeyboardInterrupt:
        if runs.live: runs.stop(runs.live["id"])
        web.http.shutdown()
        print("\nStopped.")
    return 0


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
