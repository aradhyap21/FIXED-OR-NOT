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


def found(result, id): return next(f for f in result["findings"] if f["id"].split(":")[0] == id)


def attack_map(base, **changes): return Run({"base_url": base, "map": json.loads(json.dumps(APP_MAP)) | changes}).run()


def test_a_wrong_address_in_the_map_is_not_tried_rather_than_safe(vulnerable):
    note = json.loads(json.dumps(APP_MAP["resources"][0]))
    note["read"]["path"] = note["delete"]["path"] = "/note/{id}"
    r = attack_map(vulnerable, resources=[note], admin=[{"path": "/staff"}], login={"path": "/signin"})
    s = states(r)
    assert [s[i] for i in ("idor-read", "read-noauth", "idor-delete", "admin-open", "secret-in-reply", "sqli-login")] == ["skipped"] * 6
    assert {w["id"]: w["ok"] for w in r["works"]} == {"own-login": False, "own-read": False, "own-list": True}


def test_no_way_to_look_at_a_note_means_deleting_was_not_tried(vulnerable):
    note = {k: v for k, v in APP_MAP["resources"][0].items() if k != "read"}
    assert states(attack_map(vulnerable, resources=[note]))["idor-delete"] == "skipped"


def test_a_page_that_was_there_before_may_answer_not_found(vulnerable):
    pages = [{"path": "/staff"}]
    assert states(attack_map(vulnerable, admin=pages, proven=["/staff"]))["admin-open"] == "safe"


def test_counting_sign_ins_are_guessed(vulnerable):
    f = found(attack(vulnerable), "token-guess")
    assert f["state"] == "open" and "tok-1 instead of tok-2" in f["request"]


@pytest.mark.parametrize("name", ["fixed.py", "fixed_in_the_database.py"])
def test_the_example_fixes_close_everything_and_ann_can_still_work(name, tmp_path):
    p, base = serve((SAMPLE / "fixes" / name).read_text(), tmp_path)
    try: r = attack_map(base, proven=["/admin/users"])
    finally: p.kill()
    assert set(states(r).values()) == {"safe"}, states(r)
    assert [w["id"] for w in r["works"]] == ["own-login", "own-read", "own-list", "own-delete"] and all(w["ok"] for w in r["works"])


@pytest.mark.parametrize("token, name, want", [("tok-2", "ben", "tok-1"), ("u010", "ben", "u009"), ("s.ben.x", "ben", "s.ann.x"), ("abc", "ben", "ann")])
def test_what_ben_guesses(token, name, want):
    from fakefix.web.attack import guesses
    out = guesses({"token": token, "username": name}, "ann")
    assert want in out and token not in out and len(out) <= 15


@pytest.mark.parametrize("status, real", [(0, False), (500, False), (429, False), (401, True), (404, True), (200, True)])
def test_only_a_real_answer_counts(status, real):
    from fakefix.web.attack import Resp, answered
    assert answered(Resp(status, {}, b"")) is real
