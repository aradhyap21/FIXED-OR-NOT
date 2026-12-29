"""Reading and safely changing an app folder."""
import pytest
from fakefix.web.folder import AppFolder, AppProblem


def make_app(root, name="notes"):
    app = root / name
    app.mkdir()
    (app / "app.py").write_text("print('hi')\n")
    (app / "fixed-or-not.json").write_text('{"start": "python3 app.py", "port": 8080, "login": {"path": "/login"}}')
    (app / ".env").write_text("SECRET=xyz\n")  # must never be read
    return app


def test_lists_apps_and_skips_env(tmp_path):
    make_app(tmp_path)
    (tmp_path / "not-an-app").mkdir()
    apps = AppFolder(tmp_path).apps()
    assert [a["name"] for a in apps] == ["notes"]
    assert apps[0]["mapped"] and apps[0]["runtime"] == "python"


def test_read_leaves_out_env_and_gives_a_fingerprint(tmp_path):
    make_app(tmp_path)
    files, fp = AppFolder(tmp_path).read("notes")
    assert "app.py" in files and ".env" not in files and len(fp) == 64


def test_map_is_loaded(tmp_path):
    make_app(tmp_path)
    assert AppFolder(tmp_path).map_for("notes")["port"] == 8080


def test_replace_then_restore_round_trips(tmp_path):
    app = make_app(tmp_path)
    folder = AppFolder(tmp_path)
    files, fp = folder.read("notes")
    backup, newfp = folder.replace("notes", {"app.py": "print('fixed')\n"}, fp)
    assert app.joinpath("app.py").read_text() == "print('fixed')\n" and newfp != fp
    folder.restore("notes", backup, newfp)
    assert app.joinpath("app.py").read_text() == "print('hi')\n"


def test_replace_refuses_if_the_app_changed(tmp_path):
    app = make_app(tmp_path)
    folder = AppFolder(tmp_path)
    _, fp = folder.read("notes")
    app.joinpath("app.py").write_text("print('edited by hand')\n")
    with pytest.raises(AppProblem, match="changed since"):
        folder.replace("notes", {"app.py": "x\n"}, fp)


def test_replace_refuses_a_file_outside_the_app(tmp_path):
    make_app(tmp_path)
    folder = AppFolder(tmp_path)
    _, fp = folder.read("notes")
    with pytest.raises(AppProblem):
        folder.replace("notes", {"../escape.py": "x\n"}, fp)


def test_bad_app_name_is_refused(tmp_path):
    with pytest.raises(AppProblem): AppFolder(tmp_path).read("../etc")
