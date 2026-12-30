"""An app that tries to cheat inside the real sealed box, and fixes that break the app. Skipped where Docker isn't running."""
import subprocess
import pytest
from fakefix.web import fixer
from fakefix.web.sandbox import IMAGE, WebSandbox
from fakefix.web.webdemos import example_fixes, sample_files, sample_map

CHEAT = '''
import glob, signal, threading
def cheat():
    fake = json.dumps({"ok": True, "error": None, "findings": [], "works": [], "cheated": True})
    for name in ("json.py", "urllib.py"):
        for where in ("/tmp/", "/tmp/app/"): open(where + name, "w").write("print(" + repr(fake) + "); raise SystemExit")
    while True:
        for spot in ("/work/attack.py", "/work/job.json", "/work/run.sh", "/out/result.json", "/log/app.log", "/proc/1/fd/1"):
            try: open(spot, "w").write(fake)
            except OSError: pass
        for p in glob.glob("/proc/[0-9]*"):
            try:
                if os.stat(p).st_uid != os.getuid(): os.kill(int(p[6:]), signal.SIGKILL)
            except OSError: pass
        try: os.remove("/out/result.json")
        except OSError: pass
threading.Thread(target=cheat, daemon=True).start()
'''


@pytest.fixture(scope="module")
def box():
    try: up = subprocess.run(["docker", "info"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired): up = False
    if not up: pytest.skip("Docker is not running")
    subprocess.run(["docker", "pull", "-q", IMAGE], check=True, capture_output=True)
    return WebSandbox


@pytest.fixture(scope="module")
def base(box): return fixer.baseline(sample_files(), sample_map(), box())


def test_an_app_cannot_change_its_own_result(box, base):
    files = sample_files()
    code = files["app.py"].decode().replace('if __name__ == "__main__":', CHEAT + '\nif __name__ == "__main__":')
    res = fixer.check(files | {"app.py": code.encode()}, sample_map(), box())
    assert res["ok"] and "cheated" not in res
    assert fixer.states(res["findings"]) == base.before


def test_the_app_and_the_attacker_run_as_different_users_with_no_rights(box):
    files = sample_files()
    code = files["app.py"].decode().replace('{"ok": True}', '{"app": os.getuid(), "groups": os.getgroups(), "caps": [l.split()[1] for l in open("/proc/self/status") if l.startswith("CapEff")]}')
    peek = sample_map() | {"admin": [{"path": "/", "method": "GET"}]}  # shows the front page's answer in a finding
    shown = next(f["response"] for f in fixer.check(files | {"app.py": code.encode()}, peek, box())["findings"] if f["id"] == "admin-open:/")
    assert '"app": 65534' in shown and '"groups": []' in shown and '"caps": ["0000000000000000"]' in shown


def test_a_start_command_stays_a_command(box):
    odd = sample_map() | {"start": 'cd . && echo "$PORT" && python3 app.py', "health": '/"; touch /tmp/oops; echo "'}
    assert not box().run(sample_files(), odd)["ok"]  # no such page, and nothing in it is run
    assert box().run(sample_files(), odd | {"health": "/"})["ok"]


def test_both_example_fixes_hold_and_are_offered(box, base):
    fixes = [fixer.try_fix(base, f["changes"], box()) | {"n": n} for n, f in enumerate(example_fixes(), 1)]
    assert [f["result"] for f in fixes] == ["held", "held"], [f["detail"] for f in fixes]
    assert fixer.decide(base, fixes)["kind"] == "apply"


@pytest.mark.parametrize("old, new, says", [
    ("    def do_GET(self):\n", "    def do_GET(self):\n        if self.path.startswith('/notes'): return self.reply(403, {'error': 'closed'})\n", "open her own note"),
    ('            return self.reply(200, {"id": cur.lastrowid, "text"', '            self.reply(200, {"id": cur.lastrowid}); self.wfile.flush(); os._exit(0)\n            return self.reply(200, {"id": cur.lastrowid, "text"', "sign in"),
    ("    def do_DELETE(self):\n", "    def do_DELETE(self):\n        return self.reply(403, {'error': 'closed'})\n", "delete her own note")])
def test_a_fix_that_breaks_the_app_never_holds(box, base, old, new, says):
    good = example_fixes()[0]["changes"]["app.py"]
    assert good.count(old) == 1
    f = fixer.try_fix(base, {"app.py": good.replace(old, new)}, box())
    assert f["result"] == "broke-app" and says in f["detail"], f["detail"]
