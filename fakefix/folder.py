"""Reads and writes the person's C files, and nothing else.

Every path comes from a name that must match NAME and must sit directly in the chosen folder.
Links are refused, so a name can never lead outside it.
"""
import hashlib, os, re, tempfile
from pathlib import Path
from .fixer import MAX_CODE

NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9 _.\-]{0,79}\.c")


class FileProblem(Exception):
    """Safe to show to the person."""


def digest(data): return hashlib.sha256(data).hexdigest()


class Folder:
    def __init__(self, path): self.path = Path(path).resolve()

    def _path(self, name):
        if not isinstance(name, str) or not NAME.fullmatch(name): raise FileProblem("That is not a C file name we can use.")
        p = self.path / name
        if p.is_symlink() or p.resolve().parent != self.path or not p.is_file(): raise FileProblem(f"{name} isn’t in your folder.")
        return p

    def names(self):
        try: found = sorted(p.name for p in self.path.iterdir() if NAME.fullmatch(p.name) and p.is_file() and not p.is_symlink())
        except OSError: return []
        return found[:200]

    def _bytes(self, name):
        p = self._path(name)
        if p.stat().st_size > MAX_CODE: raise FileProblem(f"{name} is too long. The limit is {MAX_CODE // 1000} KB.")
        return p.read_bytes()

    def read(self, name):
        """The text with plain line endings, and a fingerprint of the exact bytes."""
        data = self._bytes(name)
        try: text = data.decode("utf-8")
        except UnicodeDecodeError: raise FileProblem(f"{name} isn’t plain text.") from None
        if "\0" in text: raise FileProblem(f"{name} isn’t plain text.")
        return text.replace("\r\n", "\n"), digest(data)

    def replace(self, name, code, expected):
        """Swaps in new text, only if the file is still exactly what we tested. Returns (old bytes, new fingerprint)."""
        old = self._bytes(name)
        if digest(old) != expected: raise FileProblem(f"{name} has changed since the test, so we left it alone. Run the test again.")
        new = (code.replace("\n", "\r\n") if b"\r\n" in old else code).encode("utf-8")
        self._write(name, new)
        return old, digest(new)

    def restore(self, name, data, expected):
        if digest(self._bytes(name)) != expected: raise FileProblem(f"{name} has changed since the fix went in, so we left it alone.")
        self._write(name, data)

    def _write(self, name, data):
        """Writes beside the file and then swaps, so a crash can never leave half a program."""
        p = self._path(name)
        fd, tmp = tempfile.mkstemp(dir=self.path, prefix=".fixed-or-not-")
        try:
            with os.fdopen(fd, "wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
            os.chmod(tmp, p.stat().st_mode & 0o777)
            os.replace(tmp, p)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
