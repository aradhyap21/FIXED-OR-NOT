"""Runs a program that tries to escape the real Docker sandbox. Skipped where Docker isn't running."""
import subprocess
import pytest
from fakefix.sandbox import HANG, IMAGE, Docker

ESCAPE = r"""
#include <stdio.h>
int main(void) {
    char line[512];
    FILE *routes = fopen("/proc/net/route", "r");
    fgets(line, sizeof line, routes);  /* the header line */
    puts(fgets(line, sizeof line, routes) ? "NETWORK" : "no network");
    puts(fopen("/usr/escape", "w") ? "WRITABLE" : "read-only");
    return 0;
}
"""


def docker_running():
    try: return subprocess.run(["docker", "info"], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired): return False


@pytest.fixture(scope="module")
def docker():
    if not docker_running(): pytest.skip("Docker is not running")
    subprocess.run(["docker", "pull", "-q", IMAGE], check=True, capture_output=True)
    return Docker()


def test_program_cannot_reach_the_network_or_write_to_the_system(docker):
    build, runs = docker.run(ESCAPE, [b""])
    assert build is None and not runs[0].crashed, (build, runs)
    assert runs[0].out == b"no network\nread-only\n"


def test_crashes_and_endless_loops_are_caught(docker):
    code = """#include <stdio.h>
int main(void) { int a[2] = {0}, c = getchar(); if (c == 'L') for (;;) {} return a[c - '0']; }"""
    build, runs = docker.run(code, [b"0", b"9", b"L"])
    assert build is None and [r.crashed for r in runs] == [False, True, True] and runs[2].code == HANG


def test_program_cannot_forge_its_own_results_or_leave_notes_for_the_next_try(docker):
    code = """#include <stdio.h>
#include <unistd.h>
#include <signal.h>
int main(void) {
    const char *spots[] = {"/out/rc/0000", "/out/out/0001", "/work/prog.c", "/tmp/note", "/dev/shm/note", "/build/note", "note", "/var/tmp/note"};
    int opened = 0;
    for (int i = 0; i < 8; i++) if (fopen(spots[i], "w")) opened++;
    printf("%d %d %d %d\\n", opened, (int)getuid(), kill(1, 9) == 0, fopen("/proc/1/fd/1", "w") != NULL);
    return 0;
}"""
    build, runs = docker.run(code, [b"a", b"b"])
    assert build is None and [r.out for r in runs] == [b"0 65534 0 0\n"] * 2, (build, runs)


def test_memory_and_output_are_capped(docker):
    code = """#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(void) {
    if (getchar() == 'o') for (;;) puts("more and more");
    for (;;) { char *p = malloc(50000000); if (!p) return 3; memset(p, 1, 50000000); }
}"""
    build, runs = docker.run(code, [b"o", b"m", b"o"])
    assert build is None and all(r.code != 0 for r in runs) and len(runs[0].out) <= 65536


def test_only_expected_files_come_back_from_the_sandbox(tmp_path):
    import io, tarfile
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name in ("./out/0000", "./../escaped", "/etc/escaped", "./out/../../escaped", "./notes"):
            m = tarfile.TarInfo(name); m.size = 2; t.addfile(m, io.BytesIO(b"hi"))
        link = tarfile.TarInfo("./rc/0000"); link.type, link.linkname = tarfile.SYMTYPE, "/etc/passwd"; t.addfile(link)
    box = tmp_path / "box"
    for sub in ("out", "err", "rc"): (box / sub).mkdir(parents=True)
    Docker._unpack(buf.getvalue(), box)
    assert [str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*") if p.is_file()] == ["box/out/0000"]
