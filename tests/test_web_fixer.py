"""The compare-and-decide step, with a stand-in box so it runs without Docker.

The stand-in reads simple markers in the files and reports findings, so we can check that a fix
only counts as held when every hole it targets is closed and nothing safe has opened.
"""
import pytest
from fakefix.web import fixer
from fakefix.web.attack import finding

KEY = "sk-live-" + "A1b2C3d4" * 5  # long enough to look real to the static scan


def f(id, state): return finding(id, id, "kind", "high", state, "")


class FakeBox:
    """Reports findings from markers in app.py: OWNER_CHECK closes idor, BREAK stops the app, REGRESS opens list."""
    def run(self, files, app_map, seed=None):
        text = files["app.py"].decode()
        if "BREAK" in text: return {"ok": False, "error": "the app no longer starts", "findings": []}
        idor = "safe" if "OWNER_CHECK" in text else "open"
        lst = "open" if "REGRESS" in text else "safe"
        return {"ok": True, "error": None, "findings": [f("idor-read", idor), f("list-leak", lst)]}


APP = {"app.py": b"# vulnerable\n", "secret.py": f"TOKEN = '{KEY}'\n".encode()}
MAP = {"start": "python3 app.py", "port": 8080}


@pytest.fixture
def base():
    return fixer.baseline(APP, MAP, FakeBox(), seed="s")


def test_baseline_lists_the_open_holes_including_a_key_in_code(base):
    assert set(base.open_ids) == {"idor-read", "keys-in-code"}


def test_a_fix_that_closes_the_hole_holds_up(base):
    r = fixer.try_fix(base, {"app.py": "# OWNER_CHECK\n"}, FakeBox(), seed="s")
    # idor closed, but the key is still in secret.py, so it is not fully held yet.
    assert r["result"] == "open" and "idor-read" in r["closed"] and "keys-in-code" in r["still"]


def test_a_fix_that_closes_everything_holds(base):
    r = fixer.try_fix(base, {"app.py": "# OWNER_CHECK\n", "secret.py": "TOKEN = read_env('TOKEN')\n"}, FakeBox(), seed="s")
    assert r["result"] == "held" and set(r["closed"]) == {"idor-read", "keys-in-code"} and r["still"] == []


def test_a_fix_that_opens_a_new_hole_is_flagged(base):
    r = fixer.try_fix(base, {"app.py": "# OWNER_CHECK REGRESS\n", "secret.py": "TOKEN = read_env('T')\n"}, FakeBox(), seed="s")
    assert r["result"] == "broke-more" and "list-leak" in r["opened"]


def test_a_fix_that_stops_the_app_cant_run(base):
    r = fixer.try_fix(base, {"app.py": "# BREAK\n"}, FakeBox(), seed="s")
    assert r["result"] == "cant-run"


def test_a_fix_cannot_add_a_file_that_isnt_there(base):
    r = fixer.try_fix(base, {"brand-new.py": "x\n"}, FakeBox(), seed="s")
    assert r["result"] == "cant-run" and "does not have" in r["detail"]


def held_fix(n, app_body, secret="TOKEN = read_env('T')\n"):
    r = fixer.try_fix(fixer.baseline(APP, MAP, FakeBox(), seed="s"),
                      {"app.py": app_body, "secret.py": secret}, FakeBox(), seed="s")
    return r | {"n": n}


def test_decide_applies_when_two_different_fixes_hold(base):
    a = held_fix(1, "check = 'OWNER_CHECK one'\n")
    b = held_fix(2, "check = 'OWNER_CHECK two'\n")
    d = fixer.decide(base, [a, b])
    assert d["kind"] == "apply" and d["pick"] in (1, 2)


def test_decide_asks_when_only_one_holds(base):
    a = held_fix(1, "# OWNER_CHECK one\n")
    bad = fixer.try_fix(base, {"app.py": "# BREAK\n"}, FakeBox(), seed="s") | {"n": 2}
    d = fixer.decide(base, [a, bad])
    assert d["kind"] == "ask" and d["why"] == "one" and d["pick"] == 1


def test_decide_says_none_when_nothing_holds(base):
    bad = fixer.try_fix(base, {"app.py": "# BREAK\n"}, FakeBox(), seed="s") | {"n": 1}
    assert fixer.decide(base, [bad])["kind"] == "none"


@pytest.mark.parametrize("other", [
    "x = 'OWNER_CHECK'\n\n# checked and kept\n", "x   =   'OWNER_CHECK'  # why\n", '"""About this file."""\nx = "OWNER_CHECK"\n'])
def test_the_same_fix_with_new_comments_or_layout_is_still_one_fix(base, other):
    d = fixer.decide(base, [held_fix(1, "x = 'OWNER_CHECK'\n"), held_fix(2, other)])
    assert d["kind"] == "ask" and d["why"] == "one" and d["groups"] == [[1, 2]]


@pytest.mark.parametrize("rel, one, two, same", [
    ("a.js", "go('http://x'); // one", "go( 'http://x' );\n/* two */", True), ("a.js", "go('http://x')", "go('http://y')", False),
    ("a.html", "<p>a</p><!-- one -->", "<p>a</p>", True), ("a.sql", "select 1 -- one", "select 1", True), ("a.sql", "select 1", "select 2", False),
    ("a.py", "if a:\n  b()\nc()\n", "if a:\n  b()\n  c()\n", False), ("a.py", "x = '# not a comment'", "x = '# another'", False),
    ("a.py", "def broken(  # one", "def broken(  # two", True), ("a.css", "a { color: #fff }", "a { color: #000 }", False)])
def test_only_what_a_file_does_makes_it_different(rel, one, two, same):
    assert (fixer.bare(rel, one) == fixer.bare(rel, two)) is same


def test_the_two_example_fixes_are_really_different():
    from fakefix.web.webdemos import example_fixes, sample_files
    b = fixer.Baseline(sample_files(), {}, {})
    one, two = (x["changes"] for x in example_fixes())
    assert not fixer.same_fix(b, one, two)
