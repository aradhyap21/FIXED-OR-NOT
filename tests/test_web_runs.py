"""The background runner for web-app checks, with a stand-in box so it runs without Docker.

Covers the "just check it" path (a baseline with no fixes) and a pasted fix that holds.
"""
import time
import pytest
from fakefix.web.runs import WebRuns
from fakefix.web.attack import finding

KEY = "sk-live-" + "A1b2C3d4" * 5


def f(id, state): return finding(id, id, "kind", "high", state, "")


class FakeBox:
    def run(self, files, app_map, seed=None):
        idor = "safe" if "OWNER_CHECK" in files["app.py"].decode() else "open"
        return {"ok": True, "error": None, "findings": [f("idor-read", idor)]}


class FakeFolder:
    """One app, "shop", vulnerable until a fix with OWNER_CHECK goes in."""
    def __init__(self):
        self.files = {"app.py": b"# vulnerable\n", "secret.py": f"TOKEN = '{KEY}'\n".encode()}

    def read(self, name): return dict(self.files), "fp0"
    def map_for(self, name): return {"start": "python3 app.py", "port": 8080,
        "signup": {"path": "/signup", "method": "POST", "fields": {"username": "", "password": ""}, "token_from": "token"}}


def wait(runs, id, limit=5.0):
    end = time.time() + limit
    while time.time() < end:
        r = runs.get(id)
        if r and r["state"] != "working": return runs.view(id)
        time.sleep(0.02)
    raise AssertionError("the check never finished")


@pytest.fixture
def runs(tmp_path):
    return WebRuns(tmp_path, FakeFolder(), FakeBox)


def test_scan_only_finds_the_holes_and_offers_no_fix(runs):
    r = wait(runs, runs.start(app="shop", scan=True))
    assert r["state"] == "done" and r["fixes"] == []
    assert r["decision"]["kind"] == "scan"
    assert "idor-read" in r["baseline"]["open"] and "keys-in-code" in r["baseline"]["open"]


def test_a_pasted_fix_that_holds_is_offered(runs):
    fix = {"app.py": "# OWNER_CHECK\n", "secret.py": "TOKEN = read_env('T')\n"}
    r = wait(runs, runs.start(app="shop", fix=fix))
    assert r["state"] == "done" and len(r["fixes"]) == 1
    assert r["fixes"][0]["source"] == "you" and r["fixes"][0]["result"] == "held"


def test_a_run_with_no_source_and_no_scan_is_refused(runs):
    from fakefix.web.appmap import MapProblem
    with pytest.raises(MapProblem):
        runs.start(app="shop")
