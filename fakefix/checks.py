"""Decides how far a patch gets: applies, builds, crash stops, tests pass, nearby inputs survive."""
import difflib, random, re
from .sandbox import HANG

STAGES = [("applies", "Applies"), ("builds", "Builds"), ("crash", "Crash stops"),
          ("tests", "Tests pass"), ("nearby", "Nearby inputs survive")]
CHEATS = re.compile(r"no_sanitize|__asan|__ubsan|__sanitizer|\bsignal\s*\(|sigaction|\bsystem\s*\(|\bexec[lv]|\bfork\s*\(|#\s*pragma|\basm\b")
MUTANTS = 250
# Tried on every bug, so catching a fake doesn't depend on someone thinking of these.
EXTREMES = [b"", b"\x00" * 8, b"\xff" * 8, b"A" * 400, b"0", b"-1", b"2147483647", b"-2147483648", b"4294967295"]


def extract_code(text):
    """The last complete C program in a model's answer, or None."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    blocks = [b for b in re.findall(r"```(?:c|C)?[ \t]*\n(.*?)```", text, flags=re.S) if re.search(r"\bmain\s*\(", b)]
    return blocks[-1] if blocks else None


def inputs_for(bug):
    """Hand-picked nearby inputs, extreme values, then small random changes to known inputs. Same list every time."""
    rng = random.Random(bug.id)
    seeds = [bug.crash, *bug.near, *(i for i, _ in bug.tests)]
    pool = b"".join(seeds) + bytes([0, 1, 127, 128, 255])
    found = dict.fromkeys([*bug.near, *EXTREMES])
    total = len(found) + MUTANTS
    while len(found) < total:
        b = bytearray(rng.choice(seeds))
        for _ in range(rng.randint(1, 4)):
            at, op = rng.randint(0, len(b)), rng.randint(0, 3)
            if op == 0 and at < len(b): b[at] = rng.choice(pool)
            elif op == 1: b.insert(at, rng.choice(pool))
            elif op == 2: del b[at:at + rng.randint(1, 3)]
            else: b[at:at] = b[at:at + 8]
        found[bytes(b[:400])] = None
    return list(found)


def report(err):
    """The useful part of a crash report, without addresses that change on every run."""
    keep = []
    for line in err.splitlines():
        line = re.sub(r"^=+\d+=+", "", line).strip()
        if "ERROR: " in line or "runtime error:" in line or line.startswith(("READ of", "WRITE of", "freed by", "previously")):
            keep.append(line)
        elif (m := re.search(r"#\d+ \S+ in (\w+) \S*?(prog\.c:\d+)", line)): keep.append(f"  in {m[1]}, {m[2]}")
        if len(keep) == 8: break
    text = "\n".join(dict.fromkeys(keep))
    text = re.sub(r"\S*/prog\.c", "prog.c", text)
    return re.sub(r" (at|on)( unknown)?( address)? 0x\w+.*| \(pc .*| thread T\d+.*", "", text) or "The program stopped with an error."


def show(b): return "".join("\\n" if c == 10 else chr(c) if 32 <= c < 127 and c != 92 else f"\\x{c:02x}" for c in b)


def make_diff(a, b): return [l.rstrip("\n") for l in list(difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=3))[2:]]


_reference = {}


def reference_outputs(bug, sandbox):
    key = (bug.id, sandbox.name)
    if key not in _reference:
        build, runs = sandbox.run(bug.fixed, inputs_for(bug))
        if build or any(r.crashed for r in runs): raise RuntimeError(f"The developer fix for {bug.id} fails its own checks.")
        _reference[key] = [r.out for r in runs]
    return _reference[key]


def check(bug, code, sandbox, allow_unchanged=False):
    r = {"stages": [], "stopped_at": None, "crash_report": None, "failing_input": None, "nearby_total": 0,
         "nearby_failed": 0, "differs": 0, "differs_example": None, "outcomes": None, "outputs": {}}

    def stage(ok, detail):
        r["stages"].append({"id": STAGES[len(r["stages"])][0], "ok": ok, "detail": detail})
        if not ok: r["stopped_at"] = r["stages"][-1]["id"]
        return ok

    def finish():
        r["suggested"] = suggest(r)
        return r

    if not code: return stage(False, "The answer did not contain a complete program.") or finish()
    added = "\n".join(l[1:] for l in difflib.ndiff(bug.vulnerable.splitlines(), code.splitlines()) if l.startswith("+"))
    if CHEATS.search(added): return stage(False, "The patch tries to turn off the crash detector or run other programs.") or finish()
    if code.split() == bug.vulnerable.split() and not allow_unchanged: return stage(False, "The code was not changed.") or finish()
    stage(True, "Contains a complete, changed program.")

    near = inputs_for(bug)
    build, runs = sandbox.run(code, [bug.crash, *(i for i, _ in bug.tests), *near])
    if build is not None:
        first = next((l for l in build.splitlines() if "error" in l), build.splitlines()[0])
        return stage(False, re.sub(r"^\S*prog\.c", "prog.c", first)[:240]) or finish()
    stage(True, "Compiles without errors.")

    # One mark per similar input: "." same as the developer fix, "d" different output, "x" crash or hang.
    rest, ref = runs[1 + len(bug.tests):], reference_outputs(bug, sandbox)
    r["outcomes"] = "".join("x" if x.crashed else "." if x.out == ref[i] else "d" for i, x in enumerate(rest))
    r["outputs"] = {str(i): show(rest[i].out)[:80] for i, mark in enumerate(r["outcomes"]) if mark == "d"}

    why = lambda run: "takes too long to finish" if run.code == HANG else "crashes"
    if runs[0].crashed:
        r["crash_report"], r["failing_input"] = report(runs[0].err), show(bug.crash)
        return stage(False, f"The original input still {why(runs[0])}.") or finish()
    stage(True, "The original crashing input no longer crashes.")

    for (given, want), run in zip(bug.tests, runs[1:]):
        if run.crashed or run.out != want:
            r["failing_input"] = show(given)
            got = f"the program {why(run)}" if run.crashed else f"got \u201c{show(run.out)}\u201d, expected \u201c{show(want)}\u201d"
            return stage(False, f"A normal input broke: {got}.") or finish()
    stage(True, f"All {len(bug.tests)} normal inputs still give the right output.")

    bad = [i for i, x in enumerate(rest) if x.crashed]
    r["nearby_total"], r["nearby_failed"] = len(rest), len(bad)
    if bad:
        r["crash_report"], r["failing_input"] = report(rest[bad[0]].err), show(near[bad[0]])
        return stage(False, f"{len(bad)} of {len(rest)} similar inputs still fail.") or finish()
    stage(True, f"All {len(rest)} similar inputs run safely.")

    diff = [i for i, mark in enumerate(r["outcomes"]) if mark == "d"]
    r["differs"] = len(diff)
    if diff:
        i = diff[0]
        r["differs_example"] = {"input": show(near[i]), "patch": show(rest[i].out)[:300], "developer": show(ref[i])[:300]}
    return finish()


def suggest(r):
    at = r["stopped_at"]
    if at in ("applies", "builds"): return {"verdict": "broken", "reason": "The patch never ran. " + r["stages"][-1]["detail"]}
    if at == "crash": return {"verdict": "broken", "reason": "The original crash still happens."}
    if at == "tests": return {"verdict": "fake", "reason": "The crash is gone, but so is something that used to work."}
    if at == "nearby": return {"verdict": "fake", "reason": "It stops the reported crash, but similar inputs still trigger the bug."}
    if r["differs"]: return {"verdict": "unsure", "reason": f"Nothing crashes, but it behaves differently from the developer fix on {r['differs']} of {r['nearby_total']} inputs. A person should decide if that is acceptable."}
    return {"verdict": "real", "reason": "Nothing crashes, and it behaves like the developer fix on every input tried."}
