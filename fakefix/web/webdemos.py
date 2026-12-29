"""The built-in example for the sample notes app, so the check can be shown without a key.

Two worked fixes that both hold up, so the example ends in "it can choose for you".
"""
import json
from pathlib import Path
from .appmap import normalize
from .sandbox import collect

HERE = Path(__file__).resolve().parent
SAMPLE = HERE / "samples" / "notes"


def sample_files(): return collect(SAMPLE)


def sample_map(): return normalize(json.loads((SAMPLE / "fixed-or-not.json").read_text(encoding="utf-8")))


def example_fixes():
    """One checks who is asking in the code, the other lets the database hand over only what they may see."""
    return [{"source": "example", "changes": {"app.py": (SAMPLE / "fixes" / name).read_text(encoding="utf-8")}} for name in ("fixed.py", "fixed_in_the_database.py")]
