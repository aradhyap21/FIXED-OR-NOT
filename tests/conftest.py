"""Shared by the engine, run and server tests."""
import hashlib
from fakefix.sandbox import Local

_seen = {}


class Remembering(Local):
    """The local compiler, but the same program with the same tries is only run once per test session.

    Only for programs that always answer the same. test_sandbox.py tests the real thing.
    """
    def run(self, code, inputs):
        key = hashlib.sha256(repr((code, inputs)).encode()).digest()
        if key not in _seen: _seen[key] = super().run(code, inputs)
        return _seen[key]
