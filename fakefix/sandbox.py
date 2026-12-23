"""Compiles one C file and runs it on many inputs, with memory-error detection on.

Docker locks the program down: no network, read-only system, no privileges, capped memory, time and output.
Local runs directly on this computer, so it is only for the hand-written samples and the tests.
"""
import io, os, re, shutil, subprocess, tarfile, tempfile, uuid
from dataclasses import dataclass
from pathlib import Path

# Pinned by content, so the compiler can't change underneath us. To update it, see docs/DEPENDENCIES.md.
IMAGE = os.environ.get("FFD_IMAGE", "gcc:14@sha256:5a07fd96b737548c7e4a006560bbec0b7b9ee49903d23b25d0241def7d372567")
CRASH, HANG = 99, 124
SCRIPT = """cd /work 2>/dev/null || cd "$1"
ulimit -f 2048
export ASAN_OPTIONS=exitcode=99:detect_leaks=0:allocator_may_return_null=1 UBSAN_OPTIONS=halt_on_error=1:exitcode=99:print_stacktrace=1
gcc -std=gnu11 -g -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all -o prog prog.c -lm 2>build.log || exit 0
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

    @property
    def died(self):
        """Crashed or hung. Unlike `crashed`, a program that chooses to return 1 has not died."""
        return self.code == HANG or self.code > 128 or (self.code == CRASH and ("Sanitizer" in self.err or "runtime error:" in self.err))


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


# Runs as root inside the container, but every compile and every program runs as "nobody".
# So a program under test cannot touch the results, read the other inputs, or leave anything behind for the next try.
SEALED = """umask 022
as() { u=$1; shift; setpriv --reuid=$u --regid=$u --clear-groups --no-new-privs -- "$@"; }
mkdir /out/out /out/err /out/rc /out/bin
export ASAN_OPTIONS=exitcode=99:detect_leaks=0:allocator_may_return_null=1 UBSAN_OPTIONS=halt_on_error=1:exitcode=99:print_stacktrace=1
cd /build
TMPDIR=/build as 65533 timeout -s KILL 60 gcc -std=gnu11 -g -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all -I/work -o /build/prog /work/prog.c -lm 2>/out/build.log </dev/null
if [ -f /build/prog ]; then
  cp /build/prog /out/bin/prog; chmod 755 /out/bin/prog; cd /
  hangs=0
  for f in /work/in/*; do
    k=${f##*/}
    if [ $hangs -ge 3 ]; then : >"/out/out/$k"; : >"/out/err/$k"; echo 124 >"/out/rc/$k"; continue; fi
    (ulimit -f 256; as 65534 timeout 2 /out/bin/prog <"$f" >"/out/out/$k" 2>"/out/err/$k")
    c=$?
    echo $c >"/out/rc/$k"
    [ $c -eq 124 ] && hangs=$((hangs + 1))
    [ $c -ne 0 ] && as 65534 sh -c 'kill -9 -1' 2>/dev/null
  done
  touch /out/built
fi
cd /out && tar -cf - --exclude=bin .
"""
RESULT = re.compile(r"\./(?:(?:out|err|rc)/\d{4}|build\.log|built)")
MAX_RESULTS = 200_000_000


class Docker(Local):
    name = "docker"

    def __init__(self, image=IMAGE): self.image, self.current, self.stopped = image, None, False

    def stop(self):
        """Ends the running container, and refuses to start another."""
        self.stopped = True
        if self.current: subprocess.run(["docker", "kill", self.current], capture_output=True)

    def _launch(self, d):
        if self.stopped: raise SandboxError("Stopped.")
        self.current = name = "ffd-" + uuid.uuid4().hex[:12]
        # Readable by the unprivileged user inside the container. The parent folder stays private to this account.
        (d / "seal").mkdir()
        for part in ("prog.c", "input.h", "in"): shutil.move(d / part, d / "seal" / part)
        (d / "seal" / "run.sh").write_text(SEALED, newline="\n")
        for p in [d / "seal", *(d / "seal").rglob("*")]: p.chmod(0o755 if p.is_dir() else 0o644)
        d.chmod(0o711)
        cmd = ["docker", "run", "--rm", "--name", name, "--network", "none", "--ipc", "none", "--read-only", "--cap-drop", "ALL",
               "--cap-add", "SETUID", "--cap-add", "SETGID", "--cap-add", "KILL",
               "--security-opt", "no-new-privileges", "--pids-limit", "64", "--memory", "1g", "--memory-swap", "1g", "--cpus", "2", "--user", "0:0",
               "--tmpfs", "/build:rw,exec,nosuid,nodev,size=128m,mode=755,uid=65533,gid=65533", "--tmpfs", "/out:rw,exec,nosuid,nodev,size=192m,mode=755",
               "-v", f"{d / 'seal'}:/work:ro", "-w", "/", self.image, "sh", "/work/run.sh"]
        try: p = subprocess.run(cmd, capture_output=True, timeout=600)
        except FileNotFoundError: raise SandboxError("Docker is not installed.") from None
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True)
            raise SandboxError("The test sandbox took too long.") from None
        finally: self.current = None
        if self.stopped: raise SandboxError("Stopped.")
        self._unpack(p.stdout, d)
        return p

    @staticmethod
    def _unpack(data, d):
        """Copies only the files we expect out of the container's answer. Names from inside are never trusted as paths."""
        if len(data) > MAX_RESULTS: raise SandboxError("The test sandbox sent back too much.")
        try:
            with tarfile.open(fileobj=io.BytesIO(data)) as t:
                for m in t:
                    if not (m.isreg() and RESULT.fullmatch(m.name)): continue
                    body = t.extractfile(m).read()
                    if m.name == "./built": (d / "prog").touch()
                    else: (d / m.name[2:]).write_bytes(body)
        except tarfile.TarError: pass  # an empty answer means the container never started; run() explains that
