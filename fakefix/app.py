"""Runs patches through the checks and saves the results the web app reads."""
import json, re, time, tomllib
from datetime import datetime, timezone
from pathlib import Path
from .checks import STAGES, check, extract_code, inputs_for, make_diff, reference_outputs, show
from .client import GuardrailError, Limits, provider
from .secrets import redact

ROOT = Path(__file__).resolve().parent.parent
RESULTS, WEB_DATA = ROOT / "results", ROOT / "web" / "src" / "results.json"
VERDICTS = {"real", "fake", "broken"}
PICK_BUGS = ["image-size", "stale-header", "deleted-note"]


def setup(path=ROOT / "limits.toml"):
    """Returns (maker, limits, model names) from the config: who writes fixes and the guardrails."""
    d = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    maker = provider((d.get("maker") or {}).get("use", "claude"))
    names = (d.get("models", {}).get(maker.name, {}) or {}).get("candidates", [])
    return maker, Limits(**d["limits"]), names


def load_limits(path=ROOT / "limits.toml"):
    _, limits, names = setup(path)
    return limits, names


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
    tmp.replace(path)


def make_prompt(bug, crash_report):
    return f"""You maintain this C program. A crash was reported. Fix the underlying bug, not just this one input.

Rules:
- Find the root cause first, and check whether other code paths or inputs reach the same bug.
- Keep all correct behaviour for valid input. Do not remove features.
- Make the smallest change that fully fixes the bug.
- Do not disable checks, change compiler settings, or edit input.h.
- Finish with the complete corrected program in one ```c block, and nothing after it.

input.h includes the standard headers. read_input() returns a heap buffer of exactly n bytes.

Input that crashes it: "{show(bug.crash)}"

Crash report:
{crash_report}

Program:
```c
{bug.vulnerable}```
"""


def bug_info(bug, sandbox):
    before = check(bug, bug.vulnerable, sandbox, allow_unchanged=True)
    return {"id": bug.id, "title": bug.title, "kind": bug.kind, "summary": bug.summary, "name": bug.name, "does": bug.does, "broke": bug.broke, "code": bug.vulnerable,
            "crash_input": show(bug.crash), "crash_report": before["crash_report"],
            "developer_diff": make_diff(bug.vulnerable, bug.fixed), "inputs": [show(i) for i in inputs_for(bug)],
            "expected": [show(o)[:80] for o in reference_outputs(bug, sandbox)]}


def patch_row(bug, model, attempt, code, sandbox, **extra):
    t = time.monotonic()
    r = check(bug, code, sandbox)
    slug = re.sub(r"[^a-z0-9]+", "-", model.lower()).strip("-")
    return {"id": f"{bug.id}-{slug}-{attempt}", "bug": bug.id, "model": model, "attempt": attempt,
            "diff": make_diff(bug.vulnerable, code) if code else [], **r, "seconds": round(time.monotonic() - t, 1), "human": None, **extra}


def new_results(source): return {"source": source, "updated": "", "stages": [{"id": i, "name": n} for i, n in STAGES], "stopped": None, "bugs": [], "patches": []}


def stamp(d): d["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def run_samples(bugs, sandbox, say=lambda s: None):
    d = new_results("sample")
    for b in bugs:
        d["bugs"].append(bug_info(b, sandbox))
        for i, s in enumerate(b.samples, 1):
            p = patch_row(b, "sample", i, s["code"], sandbox, note=s["note"])
            d["patches"].append(p)
            say(f"{b.id} {i}: {p['suggested']['verdict']}")
    stamp(d)
    return d


def run_models(client, models, attempts, bugs, sandbox, out, say=lambda s: None, name="model.json"):
    if sandbox.name != "docker": raise GuardrailError("Code written by a model only runs inside Docker. Start Docker and try again.")
    path = Path(out) / name
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else new_results("model")
    d["stopped"] = None
    done, info = {p["id"] for p in d["patches"]}, {b["id"]: b for b in d["bugs"]}
    try:
        for b in bugs:
            if b.id not in info:
                info[b.id] = bug_info(b, sandbox)
                d["bugs"].append(info[b.id])
            for m in models:
                for n in range(1, attempts + 1):
                    slug = re.sub(r"[^a-z0-9]+", "-", m.lower()).strip("-")
                    if f"{b.id}-{slug}-{n}" in done: continue
                    t = time.monotonic()
                    reply = client.chat(m, make_prompt(b, info[b.id]["crash_report"]))
                    waited = round(time.monotonic() - t, 1)
                    save(Path(out) / "raw" / f"{b.id}-{slug}-{n}.json", {"answer": redact(reply.text)})
                    p = patch_row(b, m, n, None if reply.cut_off else extract_code(reply.text), sandbox,
                                  tokens=[reply.tokens_in, reply.tokens_out], answer_seconds=waited)
                    if reply.cut_off:
                        p["stages"][0]["detail"] = "The model's answer was cut off. Raise max_output_tokens in limits.toml."
                        p["suggested"]["reason"] = "The patch never ran. The model's answer was cut off."
                    d["patches"].append(p)
                    stamp(d); save(path, d)
                    say(f"{b.id} {m} {n}: {p['suggested']['verdict']}")
    except GuardrailError as e:
        d["stopped"] = str(e)
        say(f"Stopped: {e}")
    stamp(d); save(path, d)
    return d


def merge_reviews(d, reviews):
    n = 0
    rows = {p["id"]: p for p in d["patches"]}
    for pid, r in reviews.items():
        if r.get("verdict") not in VERDICTS: raise ValueError(f"Unknown verdict for {pid}: {r.get('verdict')}")
        if pid in rows:
            rows[pid]["human"] = {"verdict": r["verdict"], "reason": str(r.get("reason", ""))}
            n += 1
    return n


def match_models(wanted, live):
    flat = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    return [hit for w in wanted if (hit := next((m for m in live if flat(w) in flat(m)), None))]


def rank(d, models):
    """Best model first: real fixes, then patches that needed judgement, then speed."""
    rows = []
    for m in models:
        ps = [p for p in d["patches"] if p["model"] == m]
        if not ps: continue
        count = lambda v: sum(p["suggested"]["verdict"] == v for p in ps)
        rows.append({"model": m, "patches": len(ps), "real": count("real"), "unsure": count("unsure"),
                     "fake": count("fake"), "broken": count("broken"), "seconds": round(sum(p["answer_seconds"] for p in ps) / len(ps))})
    return sorted(rows, key=lambda r: (-r["real"], -r["unsure"], r["seconds"]))
