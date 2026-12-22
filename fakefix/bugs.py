"""Loads the bug collection in bugs/."""
import json
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "bugs"


@dataclass
class Bug:
    id: str
    title: str
    kind: str
    summary: str
    vulnerable: str
    fixed: str
    crash: bytes
    tests: list  # (input, expected output)
    near: list   # inputs close to the crash
    samples: list = field(default_factory=list)
    name: str = ""   # everyday words for the web app
    does: str = ""
    broke: str = ""


def load_bugs(root=ROOT):
    bugs, raw = [], lambda s: s.encode("latin-1")
    for d in sorted(p for p in Path(root).iterdir() if p.is_dir()):
        m = json.loads((d / "bug.json").read_text())
        samples = [dict(s, code=(d / f"sample{i}.c").read_text())
                   for i, s in enumerate(json.loads((d / "samples.json").read_text()), 1)]
        bugs.append(Bug(m["id"], m["title"], m["kind"], m["summary"], (d / "vulnerable.c").read_text(),
                        (d / "fixed.c").read_text(), raw(m["crash"]),
                        [(raw(i), raw(o)) for i, o in m["tests"]], [raw(x) for x in m["near"]], samples, m["name"], m["does"], m["broke"]))
    return bugs
