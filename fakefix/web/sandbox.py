"""Runs a copy of the person's app in a sealed box and lets the two test users loose on it.

The box has no internet, a read-only disk apart from scratch space, no extra powers, and a time
and memory limit. The app and the checks run as two different users with no rights. Nothing here can reach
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


# Root only starts things and keeps the result. The app runs as one user with no rights and the attacker as another,
# so the app can't change the attacker, stop it, or write the result. Nothing from the map is put into this script.
RUN_SH = r"""umask 022
as() { u=$1; shift; setpriv --reuid=$u --regid=$u --clear-groups --no-new-privs -- "$@"; }
export HOME=/tmp
as 65534 cp -r /work/app /tmp/app
cd /tmp/app
PORT=$1 NOTES_DB=/tmp/app/.fixed-or-not.db as 65534 timeout 300 sh /work/start.sh >/log/app.log 2>&1 </dev/null &
app=$!
cd /
up=
for i in $(seq 1 50); do
  if as 65533 python3 -I -c "import json, urllib.request as u; j = json.load(open('/work/job.json')); u.urlopen(j['base_url'] + j['map'].get('health', '/'), timeout=2)" 2>/dev/null; then up=1; break; fi
  kill -0 $app 2>/dev/null || break
  sleep 0.4
done
if [ -n "$up" ]; then
  as 65533 timeout 120 python3 -I /work/attack.py /work/job.json >/out/result.json 2>/dev/null </dev/null || \
    printf '%s' '{"ok":false,"error":"The checks could not finish.","findings":[]}' >/out/result.json
else
  printf '%s' '{"ok":false,"error":"The app did not start in time. Check its start command and the log below.","findings":[]}' >/out/result.json
fi
kill $app 2>/dev/null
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
            (d / "seal" / "start.sh").write_text(start + "\n", encoding="utf-8", newline="\n")
            (d / "seal" / "run.sh").write_text(RUN_SH, newline="\n")
            for p in [d / "seal", *(d / "seal").rglob("*")]: p.chmod(0o755 if p.is_dir() else 0o644)
            d.chmod(0o711)
            out, log = self._launch(d, port)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        try:
            result = json.loads(out)
        except ValueError:
            raise WebSandboxError("The sealed box did not send back a readable answer.") from None
        result["app_log"] = log[-4000:]
        return result

    def _launch(self, d, port):
        self.current = name = "ffweb-" + uuid.uuid4().hex[:12]
        cmd = ["docker", "run", "--rm", "--name", name, "--network", "none", "--ipc", "none", "--read-only",
               "--cap-drop", "ALL", "--cap-add", "SETUID", "--cap-add", "SETGID", "--cap-add", "KILL", "--security-opt", "no-new-privileges", "--pids-limit", "256",
               "--memory", "1g", "--memory-swap", "1g", "--cpus", "2", "--user", "0:0",
               "--tmpfs", "/tmp:rw,exec,nosuid,nodev,size=256m,mode=1777",
               "--tmpfs", "/out:rw,noexec,nosuid,nodev,size=4m,mode=700", "--tmpfs", "/log:rw,noexec,nosuid,nodev,size=16m,mode=700",
               "-v", f"{d / 'seal'}:/work:ro", "-w", "/work", self.image, "sh", "/work/run.sh", str(port)]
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
