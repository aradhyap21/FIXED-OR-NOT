"""Reads and writes the person's app folders, and nothing else.

An app is one folder directly inside the apps folder. We only ever read and write plain files
inside it, never follow links out of it, and only put back a file that was already there.
Writing is done to a side file and then swapped, so a crash can never leave half a file.
"""
import hashlib, json, os, tempfile
from pathlib import Path
from .sandbox import SKIP, WebSandboxError, collect

NAME = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-. ")
MARKS = ("fixed-or-not.json", "package.json", "app.py", "main.py", "server.js", "index.js", "manage.py")


class AppProblem(Exception):
    """Safe to show to the person."""


def digest(data): return hashlib.sha256(data).hexdigest()


def fingerprint(files):
    """One mark for the whole app, so we can tell if anything changed since we tested."""
    h = hashlib.sha256()
    for rel in sorted(files):
        h.update(rel.encode("utf-8")); h.update(b"\0"); h.update(digest(files[rel]).encode()); h.update(b"\0")
    return h.hexdigest()


def runtime_of(names):
    if "package.json" in names or any(n.endswith(".js") for n in names): return "node"
    if any(n.endswith(".py") for n in names): return "python"
    return "unknown"


class AppFolder:
    def __init__(self, path): self.path = Path(path).resolve()

    def _dir(self, name):
        if not isinstance(name, str) or not name or name in (".", "..") or not set(name) <= NAME:
            raise AppProblem("That is not an app folder name we can use.")
        p = self.path / name
        if p.is_symlink() or p.resolve().parent != self.path or not p.is_dir():
            raise AppProblem(f"{name} isn’t an app folder here.")
        return p

    def apps(self):
        """The app folders found, newest-looking first, with a guess at what each needs to run."""
        found = []
        try: kids = sorted(self.path.iterdir())
        except OSError: return []
        for p in kids:
            if not p.is_dir() or p.is_symlink() or p.name in SKIP or not set(p.name) <= NAME: continue
            try: names = {q.name for q in p.iterdir()}
            except OSError: continue
            if not names & set(MARKS): continue
            found.append({"name": p.name, "mapped": "fixed-or-not.json" in names, "runtime": runtime_of(names)})
        return found[:200]

    def read(self, name):
        """Every file of the app (minus secrets, git and packages), with a fingerprint of them all."""
        try: files = collect(self._dir(name))
        except WebSandboxError as e: raise AppProblem(str(e)) from None
        return files, fingerprint(files)

    def map_for(self, name):
        p = self._dir(name) / "fixed-or-not.json"
        if not p.is_file() or p.is_symlink(): return None
        try: return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError): raise AppProblem("fixed-or-not.json isn’t valid JSON.")

    def _file(self, app, rel):
        p = (app / rel).resolve()
        if not str(p).startswith(str(app) + os.sep) or any(part in SKIP for part in Path(rel).parts):
            raise AppProblem(f"{rel} isn’t a file we can change in this app.")
        if p.is_symlink() or not p.is_file(): raise AppProblem(f"{rel} isn’t a plain file in this app.")
        return p

    def replace(self, name, changes, expected):
        """Swap in the fix's files, only if the app is still exactly what we tested. Returns (backup, new fingerprint)."""
        app = self._dir(name)
        files, now = self.read(name)
        if now != expected: raise AppProblem(f"{name} has changed since the test, so we left it alone. Run the test again.")
        targets = {rel: self._file(app, rel) for rel in changes}  # all checked before any write
        backup = {rel: files[rel] for rel in changes}
        for rel, text in changes.items():
            self._write(targets[rel], text.encode("utf-8") if isinstance(text, str) else text)
        return backup, fingerprint(self.read(name)[0])

    def restore(self, name, backup, expected):
        app = self._dir(name)
        if self.read(name)[1] != expected:
            raise AppProblem(f"{name} has changed since the fix went in, so we left it alone.")
        for rel, data in backup.items():
            self._write(self._file(app, rel), data)

    @staticmethod
    def _write(p, data):
        fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".fixed-or-not-")
        try:
            with os.fdopen(fd, "wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
            os.chmod(tmp, p.stat().st_mode & 0o777)
            os.replace(tmp, p)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
