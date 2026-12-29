"""Runs a copy of the person's app in a sealed box and lets the two test users loose on it.

The box has no internet, a read-only disk apart from scratch space, no extra powers, and a time
and memory limit. The app and the checks run as a user with no rights. Nothing here can reach
the person's files or the network. This is the only place an app under test is ever run.
"""
import json, shutil, subprocess, tempfile, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATTACK = HERE / "attack.py"
# Pinned by digest, so the box is always the same one we checked.
IMAGE = "python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76"
SKIP = {".git", ".env", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next"}
MAX_FILE = 2_000_000
MAX_TOTAL = 40_000_000
MAX_FILES = 2000


class WebSandboxError(Exception):
    """Safe to show to the person."""


RUN_SH = r"""set -u
PORT="__PORT__"
HEALTH="__HEALTH__"
cp -a /work/app /tmp/app 2>/dev/null || true
cp /work/attack.py /tmp/attack.py
cp /work/job.json /tmp/job.json
cd /tmp/app
PORT="$PORT" NOTES_DB=/tmp/app/.fixed-or-not.db timeout 120 __START__ >/out/app.log 2>&1 &
app=$!
up=
for i in $(seq 1 50); do
  if python3 -c "import urllib.request as u; u.urlopen('http://127.0.0.1:'+'$PORT'+'$HEALTH',timeout=2)" 2>/dev/null; then up=1; break; fi
  kill -0 $app 2>/dev/null || break
  sleep 0.4
done
if [ -n "$up" ]; then
  timeout 120 python3 -I /tmp/attack.py /tmp/job.json >/out/result.json 2>/out/attack.err || \
    printf '%s' '{"ok":false,"error":"The checks could not finish.","findings":[]}' >/out/result.json
else
  printf '%s' '{"ok":false,"error":"The app did not start in time. Check its start command and the log below.","findings":[]}' >/out/result.json
fi
kill $app 2>/dev/null || true
cat /out/result.json
"""


def collect(folder):
    """Reads the app's files, leaving out secrets, git, and installed packages."""
    folder = Path(folder)
    files, total = {}, 0
    for p in sorted(folder.rglob("*")):
        rel = p.relative_to(folder)
        if any(part in SKIP for part in rel.parts): continue
        if p.is_symlink() or not p.is_file(): continue
        size = p.stat().st_size
        if size > MAX_FILE: raise WebSandboxError(f"{rel} is too large to test ({size // 1000} KB).")
        total += size
        if total > MAX_TOTAL or len(files) >= MAX_FILES: raise WebSandboxError("The app is too large to test here.")
        files[str(rel)] = p.read_bytes()
    if not files: raise WebSandboxError("No app files were found in that folder.")
    return files


class WebSandbox:
    name = "docker"

    def __init__(self, image=IMAGE): self.image, self.current, self.stopped = image, None, False

    def stop(self):
        self.stopped = True
        if self.current: subprocess.run(["docker", "kill", self.current], capture_output=True)

    def run(self, files, app_map, seed=None):
        """Starts the app from `files`, runs the checks, and returns the attacker's answer plus the app log."""
        if self.stopped: raise WebSandboxError("Stopped.")
        port = int(app_map.get("port") or 8080)
        start = app_map.get("start")
        if not start or not isinstance(start, str): raise WebSandboxError("The map has no start command.")
        d = Path(tempfile.mkdtemp(prefix="ffweb-"))
        try:
            app = d / "seal" / "app"
            app.mkdir(parents=True)
            for rel, data in files.items():
                dest = (app / rel).resolve()
                if not str(dest).startswith(str(app.resolve())): continue  # never write outside the copy
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            shutil.copy(ATTACK, d / "seal" / "attack.py")
            job = {"base_url": f"http://127.0.0.1:{port}", "map": app_map, "seed": seed or uuid.uuid4().hex}
            (d / "seal" / "job.json").write_text(json.dumps(job), encoding="utf-8")
            run_sh = (RUN_SH.replace("__PORT__", str(port))
                      .replace("__HEALTH__", app_map.get("health", "/")).replace("__START__", start))
            (d / "seal" / "run.sh").write_text(run_sh, newline="\n")
            for p in [d / "seal", *(d / "seal").rglob("*")]: p.chmod(0o755 if p.is_dir() else 0o644)
            d.chmod(0o711)
            out, log = self._launch(d)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        try:
            result = json.loads(out)
        except ValueError:
            raise WebSandboxError("The sealed box did not send back a readable answer.") from None
        result["app_log"] = log[-4000:]
        return result

    def _launch(self, d):
        self.current = name = "ffweb-" + uuid.uuid4().hex[:12]
        cmd = ["docker", "run", "--rm", "--name", name, "--network", "none", "--ipc", "none", "--read-only",
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--pids-limit", "256",
               "--memory", "1g", "--memory-swap", "1g", "--cpus", "2", "--user", "65534:65534",
               "--tmpfs", "/tmp:rw,exec,nosuid,nodev,size=256m,mode=777",
               "--tmpfs", "/out:rw,nosuid,nodev,size=16m,mode=777",
               "-v", f"{d / 'seal'}:/work:ro", "-w", "/work", self.image, "sh", "/work/run.sh"]
        try:
            p = subprocess.run(cmd, capture_output=True, timeout=360)
        except FileNotFoundError: raise WebSandboxError("Docker is not installed.") from None
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True)
            raise WebSandboxError("The check took too long and was stopped.") from None
        finally:
            self.current = None
        if self.stopped: raise WebSandboxError("Stopped.")
        return p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
