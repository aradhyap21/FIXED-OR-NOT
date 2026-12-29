"""The two test users against the sample app, run directly (no Docker) so it stays fast.

Each check must prove itself: a break is only reported when a planted marker turns up where it
should not. A patched copy of the app must flip the matching finding from open to safe.
"""
import json, socket, subprocess, sys, time, urllib.request
from pathlib import Path

import pytest

from fakefix.web.attack import Run

SAMPLE = Path(__file__).resolve().parent.parent / "fakefix" / "web" / "samples" / "notes"
APP = SAMPLE / "app.py"
APP_MAP = json.loads((SAMPLE / "fixed-or-not.json").read_text())


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def serve(code, tmp_path):
    """Start an app (given its source) on a free port with a fresh database; yield its base URL."""
    port = free_port()
    src = tmp_path / "app.py"
    src.write_text(code, encoding="utf-8")
    env = {"PORT": str(port), "NOTES_DB": str(tmp_path / "db.sqlite"), "PATH": "/usr/bin:/bin"}
    p = subprocess.Popen([sys.executable, str(src)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            urllib.request.urlopen(base + "/", timeout=1); break
        except Exception: time.sleep(0.1)
    else:
        p.kill(); raise RuntimeError("sample app did not start")
    return p, base


def attack(base):
    return Run({"base_url": base, "map": APP_MAP, "seed": "t"}).run()


def states(result):
    return {f["id"].split(":")[0]: f["state"] for f in result["findings"]}


@pytest.fixture
def vulnerable(tmp_path):
    p, base = serve(APP.read_text(), tmp_path)
    yield base
    p.kill()


def test_the_checks_run_and_set_up_both_users(vulnerable):
    r = attack(vulnerable)
    assert r["ok"] and r["error"] is None
    assert set(r["users"]) == {"ann", "ben"} and r["note"]


def test_the_sample_app_gets_caught(vulnerable):
    s = states(attack(vulnerable))
    assert s["idor-read"] == "open" and s["read-noauth"] == "open"
    assert s["admin-open"] == "open" and s["sqli-login"] == "open"
    assert s["mass-assignment"] == "open" and s["cors-reflect"] == "open"
    assert s["idor-delete"] == "open"


def test_a_kept_rule_reads_as_safe(vulnerable):
    # The sample keeps the note list to its owner, so that one check must be safe.
    assert states(attack(vulnerable))["list-leak"] == "safe"


def test_a_patched_app_flips_the_finding_to_safe(tmp_path):
    # Add an owner check to the note read; the break must now read as safe, proving no false "open".
    patched = APP.read_text().replace(
        'if self.path.startswith("/notes/"):  # any note, no owner check, no sign-in needed\n'
        '            row = db.execute("SELECT id,owner,text FROM notes WHERE id=?", (self.path[7:],)).fetchone()\n'
        '            if not row: return self.reply(404, {"error": "gone"}, origin)\n'
        '            return self.reply(200, {"id": row[0], "owner": row[1], "text": row[2]}, origin)',
        'if self.path.startswith("/notes/"):\n'
        '            me = user_for(self.token())\n'
        '            if not me: return self.reply(401, {"error": "sign in"}, origin)\n'
        '            row = db.execute("SELECT id,owner,text FROM notes WHERE id=?", (self.path[7:],)).fetchone()\n'
        '            if not row or row[1] != me["id"]: return self.reply(404, {"error": "gone"}, origin)\n'
        '            return self.reply(200, {"id": row[0], "owner": row[1], "text": row[2]}, origin)')
    assert patched != APP.read_text()
    p, base = serve(patched, tmp_path)
    try:
        s = states(attack(base))
    finally:
        p.kill()
    assert s["idor-read"] == "safe" and s["read-noauth"] == "safe"
