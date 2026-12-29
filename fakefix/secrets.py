"""Find API keys before they leave the machine: in prompts, logs, and git history."""
import re, subprocess
from pathlib import Path

PATTERN = re.compile(
    r"nvapi-[A-Za-z0-9_\-]{20,}"
    r"|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}"
    r"|sk-[A-Za-z0-9_\-]{30,}|AKIA[0-9A-Z]{16}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----")


def find_secrets(text): return PATTERN.findall(text)


# A secret written straight into the code: a secret-named thing set to a plain string.
# This is for looking at an app we check, not for our own keys, so it stays clear of
# real key shapes (which `find_secrets` catches) and never needs the value itself.
SECRET_ASSIGN = re.compile(
    r"(?i)(?:secret|password|passwd|api[_-]?key|apikey|access[_-]?token|auth[_-]?token|token|private[_-]?key)"
    r"[a-z0-9_]*\s*[:=]\s*(['\"])[^'\"\n]{6,}\1")


def hardcoded_secret(text): return bool(SECRET_ASSIGN.search(text))


def redact(text): return PATTERN.sub("[key removed]", text)


def scan_repo(root=".", staged=False):
    """Return places that hold a key, without the key itself. Default: every commit plus staged changes."""
    def git(*a):
        r = subprocess.run(["git", "-C", str(root), *a], capture_output=True)
        return r.stdout.decode("utf-8", "replace")

    sources = [("staged changes", git("diff", "--cached", "--no-color"))]
    if not staged:
        sources.append(("git history", git("log", "--all", "-p", "--no-color", "--format=commit %h")))
    hits = []
    for place, diff in sources:
        commit = file = ""
        for line in diff.splitlines():
            if line.startswith("commit "): commit = line[7:]
            elif line.startswith("+++ "): file = line[6:]
            elif line.startswith("+") and find_secrets(line):
                hits.append(f"{place}: {file}" + (f" in commit {commit}" if commit else ""))
    return sorted(set(hits))
