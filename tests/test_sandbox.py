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
