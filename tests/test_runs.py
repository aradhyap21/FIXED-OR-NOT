"""Background tests, saved runs, and changing the person's file."""
import json, os, stat, threading, time
import pytest
from fakefix import runs as runs_module
from fakefix.client import GuardrailError, Reply
from fakefix.demos import CODE, CRASH, DEMOS, WORKS
from fakefix.fixer import MAX_CODE
from fakefix.folder import FileProblem, Folder
from fakefix.runs import Busy, Runs, public
from conftest import Remembering as Local

GOOD, OTHER = [c for c in DEMOS["agree"]][-2:]
ASK = dict(kind="find", file="price.c", code=CODE, crash=CRASH, works=WORKS, fix=None, ai=0, practice=None, auto=False, after=None)


class FakeAI:
    def __init__(self, *answers): self.answers, self.prompts = list(answers), []

    def chat(self, model, prompt):
        self.prompts.append(prompt)
        a = self.answers.pop(0)
        if isinstance(a, Exception): raise a
        return Reply(f"Here:\n```c\n{a}```", 1, 1, False)


@pytest.fixture
def make(tmp_path):
    (tmp_path / "files").mkdir()
    (tmp_path / "files" / "price.c").write_text(CODE)
    return lambda *answers, box=Local: Runs(tmp_path / "runs", Folder(tmp_path / "files"), box, (lambda ai=FakeAI(*answers): (ai, "a-model")) if answers else None)


def finish(runs, **change):
    id = runs.start(**(ASK | change))
    for _ in range(600):
        if (r := runs.view(id))["state"] != "working": return r
        time.sleep(.05)
    raise AssertionError("never finished")


def on_disk(runs): return (runs.folder.path / "price.c").read_text()


def test_auto_apply_is_off_unless_asked_for(make):
    runs = make()
    r = finish(runs, practice="agree")
    assert r["decision"]["kind"] == "apply" and r["applied"] is None and on_disk(runs) == CODE


def test_auto_apply_puts_in_the_agreed_fix_and_undo_takes_it_out(make):
    runs = make()
    r = finish(runs, practice="agree", auto=True)
    pick = next(f for f in r["fixes"] if f["n"] == r["decision"]["pick"])
    assert r["applied"]["by"] == "auto" and on_disk(runs) == pick["code"]
    assert runs.undo(r["id"])["applied"]["undone"] and on_disk(runs) == CODE
    with pytest.raises(FileProblem, match="nothing to undo"): runs.undo(r["id"])


@pytest.mark.parametrize("demo", ["disagree", "none"])
def test_auto_apply_stays_out_of_it_when_the_tests_are_not_sure(make, demo):
    runs = make()
    assert finish(runs, practice=demo, auto=True)["applied"] is None and on_disk(runs) == CODE


def test_only_a_fix_that_held_up_can_be_applied(make):
    runs = make()
    r = finish(runs, practice="agree")
    bad = next(f["n"] for f in r["fixes"] if f["result"] != "held")
    for n in (bad, 99):
        with pytest.raises(FileProblem, match="held up"): runs.apply(r["id"], n)
    assert on_disk(runs) == CODE


def test_a_file_that_changed_since_the_test_is_left_alone(make):
    runs = make()
    r = finish(runs, practice="agree")
    path = runs.folder.path / "price.c"
    path.write_text(CODE + "// mine\n")
    with pytest.raises(FileProblem, match="changed since"): runs.apply(r["id"], r["decision"]["pick"])
    assert path.read_text().endswith("// mine\n")
    path.write_text(CODE); runs.apply(r["id"], r["decision"]["pick"]); path.write_text("edited")
    with pytest.raises(FileProblem, match="changed since"): runs.undo(r["id"])
    assert path.read_text() == "edited"


def test_line_endings_and_permissions_survive(make):
    runs = make()
    path = runs.folder.path / "price.c"
    path.write_bytes(CODE.replace("\n", "\r\n").encode()); path.chmod(0o640)
    r = finish(runs, practice="agree")
    runs.apply(r["id"], r["decision"]["pick"])
    data = path.read_bytes()
    assert data.count(b"\n") == data.count(b"\r\n") and stat.S_IMODE(path.stat().st_mode) == 0o640
    runs.undo(r["id"])
    assert path.read_bytes() == CODE.replace("\n", "\r\n").encode()


def test_ai_fixes_are_tested_like_any_other_and_ai_problems_keep_the_rest(make):
    r = finish(make(GOOD, GuardrailError("Reached your daily limit.")), ai=2)
    assert [f["result"] for f in r["fixes"]] == ["held"] and r["decision"]["why"] == "one" and "daily limit" in r["error"]["text"] and r["model"] == "a-model"


def test_ai_that_never_answers_is_an_error_not_a_result(make):
    r = finish(make(GuardrailError("NVIDIA did not answer")), ai=1)
    assert (r["state"], r["error"]["field"], r["decision"]) == ("failed", "ai", None)


def test_asking_again_says_how_fixes_failed_but_not_on_what(make, tmp_path):
    first = finish(make(), practice="none")
    ai = FakeAI(GOOD)
    runs = make(); runs.make_ai = lambda: (ai, "m")
    finish(runs, ai=1, after=first["id"])
    assert "still crashed on similar input" in ai.prompts[0]
    leaked = [f["example"]["typed"] for f in first["fixes"] if f["example"] and f["example"]["typed"] not in (CRASH, WORKS)]
    head = ai.prompts[0].split("Earlier fixes failed:")[1].split("Typed input")[0]
    assert leaked and not any(f'"{t}"' in head for t in leaked)


class Slow(Local):
    def __init__(self): self.gone = threading.Event()
    def run(self, code, typed): self.gone.wait(10); return super().run(code, typed[:3])
    def stop(self): self.gone.set()


def test_one_at_a_time_and_stop_frees_the_line(make):
    runs = make(box=Slow)
    id = runs.start(**(ASK | {"practice": "agree"}))
    with pytest.raises(Busy): runs.start(**(ASK | {"practice": "agree"}))
    with pytest.raises(Busy): runs.delete(id)
    assert runs.stop(id) and runs.view(id)["state"] == "stopped" and not runs.stop(id)
    runs.make_sandbox = Local
    assert finish(runs, practice="none")["state"] == "done"
    assert runs.view(id)["state"] == "stopped"


def test_a_restart_marks_an_unfinished_run_as_stopped(make):
    runs = make()
    r = finish(runs, practice="none")
    p = runs.dir / f"{r['id']}.json"
    p.write_text(json.dumps(json.loads(p.read_text()) | {"state": "working"}))
    assert make().view(r["id"])["state"] == "stopped"


@pytest.mark.skipif(os.name != "posix", reason="Unix permissions")
def test_saved_runs_are_private_and_hide_the_backup(make):
    runs = make()
    r = finish(runs, practice="agree", auto=True)
    p = runs.dir / f"{r['id']}.json"
    assert stat.S_IMODE(p.stat().st_mode) == 0o600 and stat.S_IMODE(runs.dir.stat().st_mode) == 0o700
    assert "_old" in p.read_text() and "_" not in {k[0] for k in runs.view(r["id"])} | {k[0] for f in public(runs.get(r["id"]))["fixes"] for k in f}


def test_old_runs_are_forgotten_but_not_ones_that_can_be_undone(make, monkeypatch):
    monkeypatch.setattr(runs_module, "KEEP", 1)
    runs = make()
    kept = finish(runs, practice="agree", auto=True)["id"]
    ids = []
    for _ in range(2):
        ids.append(finish(runs, code=CODE, file=None, practice="none")["id"])
    left = {r["id"] for r in runs.all()}
    assert kept in left and ids[0] not in left and ids[1] in left


# The folder

@pytest.mark.parametrize("name", ["../secret.c", "/etc/passwd", "a/b.c", "..", ".hidden.c", "price.txt", "price.c\0", "price.c\n", "", None, "x" * 90 + ".c", "..\\x.c", "C:price.c"])
def test_names_that_lead_elsewhere_are_refused(make, name, tmp_path):
    (tmp_path / "secret.c").write_text("secret")
    with pytest.raises(FileProblem): make().folder.read(name)


def test_links_are_refused(make, tmp_path):
    f = make().folder
    (tmp_path / "secret.c").write_text("secret")
    (f.path / "link.c").symlink_to(tmp_path / "secret.c")
    assert "link.c" not in f.names()
    with pytest.raises(FileProblem): f.read("link.c")


@pytest.mark.parametrize("data", [b"x" * (MAX_CODE + 1), b"\xff\xfe\x00", b"int\0main"])
def test_files_that_are_not_small_text_are_refused(make, data):
    f = make().folder
    (f.path / "odd.c").write_bytes(data)
    with pytest.raises(FileProblem): f.read("odd.c")
