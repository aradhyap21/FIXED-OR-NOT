"""Compiles one C file and runs it on many inputs, with memory-error detection on.

Docker locks the program down: no network, read-only system, no privileges, capped memory, time and output.
Local runs directly on this computer, so it is only for the hand-written samples and the tests.
"""
import os, shutil, subprocess, tempfile, uuid
from dataclasses import dataclass
from pathlib import Path

IMAGE = os.environ.get("FFD_IMAGE", "gcc:14")
CRASH, HANG = 99, 124
SCRIPT = """cd /work 2>/dev/null || cd "$1"
ulimit -f 2048
export ASAN_OPTIONS=exitcode=99:detect_leaks=0:allocator_may_return_null=1 UBSAN_OPTIONS=halt_on_error=1:exitcode=99:print_stacktrace=1
gcc -std=gnu11 -g -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all -o prog prog.c 2>build.log || exit 0
hangs=0
for f in in/*; do
  k=${f#in/}
  if [ $hangs -ge 3 ]; then : >"out/$k"; : >"err/$k"; echo 124 >"rc/$k"; continue; fi
  timeout 2 ./prog <"$f" >"out/$k" 2>"err/$k"
  c=$?
  echo $c >"rc/$k"
  [ $c -eq 124 ] && hangs=$((hangs + 1))
done
"""


@dataclass
class Run:
    code: int
    out: bytes
    err: str

    @property
    def crashed(self): return self.code != 0


class SandboxError(Exception): pass


class Local:
    name = "local"

    def _launch(self, d): return subprocess.run(["sh", "run.sh", str(d)], cwd=d, capture_output=True, timeout=600)

    def run(self, code, inputs):
        """Returns (build error or None, [Run per input])."""
        d = Path(tempfile.mkdtemp(prefix="ffd-"))
        try:
            for sub in ("in", "out", "err", "rc"): (d / sub).mkdir()
            (d / "prog.c").write_text(code)
            shutil.copy(Path(__file__).resolve().parent.parent / "bugs" / "input.h", d)
            (d / "run.sh").write_text(SCRIPT, newline="\n")
            for i, data in enumerate(inputs): (d / "in" / f"{i:04}").write_bytes(data)
            p = self._launch(d)
            if not (d / "prog").exists():
                log = d / "build.log"
                if not log.exists() or not log.read_text(errors="replace").strip():
                    raise SandboxError("The test sandbox did not start: " + p.stderr.decode(errors="replace")[-400:])
                return log.read_text(errors="replace"), []
            runs = []
            for i in range(len(inputs)):
                k = f"{i:04}"
                try: rc = int((d / "rc" / k).read_text())
                except (OSError, ValueError): raise SandboxError("The test sandbox stopped before finishing.") from None
                runs.append(Run(rc, (d / "out" / k).read_bytes()[:65536], (d / "err" / k).read_text(errors="replace")[:20000]))
            return None, runs
        finally:
            shutil.rmtree(d, ignore_errors=True)


class Docker(Local):
    name = "docker"

    def __init__(self, image=IMAGE): self.image = image

    def _launch(self, d):
        name = "ffd-" + uuid.uuid4().hex[:12]
        user = ["--user", f"{os.getuid()}:{os.getgid()}"] if hasattr(os, "getuid") else []
        cmd = ["docker", "run", "--rm", "--name", name, "--network", "none", "--read-only", "--cap-drop", "ALL",
               "--security-opt", "no-new-privileges", "--pids-limit", "64", "--memory", "1g", "--cpus", "2",
               "--tmpfs", "/tmp:rw,size=256m", *user, "-v", f"{d}:/work", "-w", "/work", self.image, "sh", "/work/run.sh"]
        try: return subprocess.run(cmd, capture_output=True, timeout=600)
        except FileNotFoundError: raise SandboxError("Docker is not installed.") from None
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True)
            raise SandboxError("The test sandbox took too long.") from None
