import subprocess
from fakefix.secrets import find_secrets, redact, scan_repo

KEY = "nvapi-" + "TESTONLY" * 6


def test_finds_and_redacts_known_key_shapes():
    for s in (KEY, "ghp_" + "a" * 36, "sk-ant-api03-" + "b" * 40):
        assert find_secrets("x " + s) and s not in redact("x " + s)


def test_ignores_placeholder_text():
    assert not find_secrets("NVIDIA_API_KEY=your-key-here  nvapi-...")


def git(p, *a): subprocess.run(["git", "-C", p, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)


def test_scan_finds_a_key_deleted_in_a_later_commit(tmp_path):
    git(tmp_path, "init", "-q")
    f = tmp_path / "a.txt"
    f.write_text(KEY); git(tmp_path, "add", "."); git(tmp_path, "commit", "-qm", "1")
    f.write_text("clean"); git(tmp_path, "add", "."); git(tmp_path, "commit", "-qm", "2")
    hits = scan_repo(tmp_path)
    assert hits and KEY not in str(hits)


def test_scan_finds_a_staged_key(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "a.txt").write_text(KEY); git(tmp_path, "add", ".")
    assert scan_repo(tmp_path, staged=True)
