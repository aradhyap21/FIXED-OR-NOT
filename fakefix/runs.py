"""Runs one job at a time in the background, saves what happened, and applies or undoes a fix."""
import base64, json, os, re, secrets, threading
from datetime import datetime, timezone
from pathlib import Path
from . import fixer
from .checks import extract_code
from .client import GuardrailError
from .demos import CODE, CRASH, DEMOS, WORKS
from .folder import FileProblem
from .sandbox import SandboxError
from .secrets import redact

RUN_ID = re.compile(r"[0-9a-f]{16}")
KEEP = 50


class Busy(Exception): pass


def now(): return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def public(run):
    """What the browser may see. Names starting with _ stay on the server."""
    clean = lambda d: {k: v for k, v in d.items() if not k.startswith("_")}
    return clean(run) | {"fixes": [clean(f) for f in run["fixes"]]}


def blank_fix(n, source): return {"n": n, "source": source, "state": "waiting", "code": None, "diff": [], "result": None, "detail": "", "marks": None,
                                  "answers": {}, "crash_answer": None, "report": None, "size": 0, "crashed": 0, "changed": 0, "example": None}


class Runs:
    def __init__(self, where, folder, make_sandbox, make_ai=None):
        """make_sandbox() gives a fresh sandbox. make_ai() gives (client, model name), or raises GuardrailError."""
        self.dir, self.folder, self.make_sandbox, self.make_ai = Path(where), folder, make_sandbox, make_ai
        self.dir.mkdir(parents=True, exist_ok=True)
        if os.name == "posix": self.dir.chmod(0o700)
        self.lock, self.live, self.sandbox = threading.RLock(), None, None
        for p in self.dir.glob("*.json"):  # a run that was cut off by a restart will never finish
            r = self._load(p.stem)
            if r and r["state"] == "working": r["state"] = "stopped"; self._save(r)

    # Saved runs

    def _file(self, id):
        if not isinstance(id, str) or not RUN_ID.fullmatch(id): return None
        return self.dir / f"{id}.json"

    def _load(self, id):
        p = self._file(id)
        try: return json.loads(p.read_text(encoding="utf-8")) if p else None
        except (OSError, ValueError): return None

    def _save(self, run):
        p = self._file(run["id"])
        body = {k: v for k, v in run.items() if k != "_stop"} | {"fixes": [{k: v for k, v in f.items() if k != "_runs"} for f in run["fixes"]]}
        fd = os.open(p.with_suffix(".tmp"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(body, f)
        p.with_suffix(".tmp").replace(p)

    def get(self, id):
        with self.lock:
            if self.live and self.live["id"] == id: return self.live
            return self._load(id)

    def view(self, id):
        """A copy for the browser, taken while nothing is changing it."""
        with self.lock:
            run = self.get(id)
            return json.loads(json.dumps(public(run))) if run else None

    def all(self):
        with self.lock:
            rows = [r for p in self.dir.glob("*.json") if (r := self.get(p.stem))]
        rows.sort(key=lambda r: (r["created"], r["id"]), reverse=True)
        return [{"id": r["id"], "kind": r["kind"], "created": r["created"], "state": r["state"], "file": r["file"], "crash": r["crash"], "fixes": len(r["fixes"]),
                 "held": sum(f["result"] == "held" for f in r["fixes"]), "decision": (r["decision"] or {}).get("kind"),
                 "applied": bool(r["applied"] and not r["applied"]["undone"])} for r in rows]

    def delete(self, id):
        with self.lock:
            if self.live and self.live["id"] == id: raise Busy("Stop this test before you delete it.")
            p = self._file(id)
            if not p or not p.exists(): return False
            p.unlink()
            return True

    def _trim(self):
        """Forgets the oldest runs, but never one whose fix could still be undone."""
        for row in self.all()[KEEP:]:
            if not row["applied"] and row["state"] != "working": self.delete(row["id"])

    # Doing the work

    def start(self, *, kind, file, code, crash, works, fix, ai, practice, auto, after):
        with self.lock:
            if self.live: raise Busy("Another test is running. Wait for it, or stop it.")
            fingerprint = None
            if file:
                text, fingerprint = self.folder.read(file)
                if text != code: raise FileProblem(f"{file} has changed since you opened it. Open it again.")
            earlier = self._load(after) if after else None
            if practice: code, crash, works, file, fingerprint = CODE, CRASH, WORKS, file if code == CODE else None, fingerprint if code == CODE else None
            sources = ["practice"] * len(DEMOS[practice]) if practice else (["you"] if fix else []) + ["ai"] * ai
            run = {"id": secrets.token_hex(8), "kind": kind, "created": now(), "state": "working", "step": "original", "error": None, "file": file, "code": code,
                   "crash": crash, "works": works, "auto": bool(auto and file), "practice": practice, "model": None, "tries": [], "old": [], "unstable": [],
                   "crash_report": None, "works_answer": None, "fixes": [blank_fix(i, s) for i, s in enumerate(sources, 1)], "decision": None, "applied": None,
                   "_fingerprint": fingerprint, "_stop": False}
            self.live, self.sandbox = run, self.make_sandbox()
            self._save(run)
        given = DEMOS[practice] if practice else [fix] if fix else []
        failed = [self._lesson(f) for f in earlier["fixes"] if f["result"] in ("crashed", "changed", "broken")] if earlier else []
        threading.Thread(target=self._work, args=(run, given, failed), daemon=True).start()
        return run["id"]

    @staticmethod
    def _lesson(f):
        """Says how a fix failed, but not on which input, so the next one can't be fitted to our tests."""
        lines = [l for l in f["diff"] if l[:1] in "+-"][:12]
        why = {"crashed": "still crashed on similar input", "changed": "changed answers that were right", "broken": "did not build or run"}[f["result"]]
        return f"{why}: {' '.join(' '.join(l.split()) for l in lines)[:400]}"

    def _work(self, run, given, failed):
        try:
            crash = fixer.parse_typed(run["crash"])
            works = fixer.parse_typed(run["works"]) if run["works"] is not None else None
            base = fixer.baseline(run["code"], crash, works, self.sandbox)
            with self.lock: run.update(base.public(), step="fixes")
            ai = None
            for f in list(run["fixes"]):
                if run["_stop"]: return
                if f["source"] == "ai":
                    f["state"] = "asking"
                    try:
                        ai = ai or self._connect(run)
                        code, problem = self._ask(ai, run["code"], crash, works, base.report, failed)
                    except GuardrailError as e:
                        tested = [g for g in run["fixes"] if g["state"] == "done"]
                        if not tested: raise
                        with self.lock:  # keep what was tested, and say why there is no more
                            run["fixes"], run["error"] = tested, {"field": "ai", "text": redact(str(e))}
                        break
                else: code, problem = given[f["n"] - 1], None
                if run["_stop"]: return
                f["state"] = "testing"
                result = fixer.try_fix(base, code, self.sandbox)
                if problem: result["detail"] = problem
                with self.lock: f.update(result, state="done")
            with self.lock:
                if run["_stop"]: return
                run["decision"] = fixer.decide(base, run["fixes"])
                if run["auto"] and run["kind"] == "find" and run["decision"]["kind"] == "apply":
                    try: self._apply(run, run["decision"]["pick"], "auto")
                    except (FileProblem, OSError) as e: run["error"] = {"field": "file", "text": str(e) if isinstance(e, FileProblem) else "We couldn’t write to your file."}
                run["state"] = "done"
        except fixer.FixError as e: self._fail(run, e.field, str(e))
        except (GuardrailError, SandboxError) as e: self._fail(run, "ai" if isinstance(e, GuardrailError) else "sandbox", redact(str(e)))
        except Exception as e:  # never leave the page waiting; the details stay in the terminal
            print(f"Unexpected problem: {type(e).__name__}: {redact(str(e))[:300]}")
            self._fail(run, "app", "Something went wrong on our side. The terminal has the details.")
        finally:
            with self.lock:
                if not run["_stop"]:  # a stopped run was saved when it stopped, and may be deleted by now
                    self.live = self.sandbox = None
                    self._save(run)
                    self._trim()

    def _fail(self, run, field, text):
        with self.lock:
            run["state"], run["error"] = "failed", {"field": field, "text": text}

    def _connect(self, run):
        if not self.make_ai: raise GuardrailError("The AI isn’t set up.")
        client, run["model"] = self.make_ai()
        return client, run["model"]

    @staticmethod
    def _ask(ai, code, crash, works, crash_report, failed):
        client, model = ai
        tag = "program-" + secrets.token_hex(6)
        reply = client.chat(model, fixer.make_prompt(code, crash, works, crash_report, tag, failed))
        if reply.cut_off: return None, "The AI’s answer was cut off."
        return extract_code(reply.text), None

    def stop(self, id):
        with self.lock:
            run = self.live
            if not run or run["id"] != id: return False
            run["_stop"], run["state"], box = True, "stopped", self.sandbox
            self.live = self.sandbox = None  # an AI answer can take minutes, so don't make the next test wait for it
            self._save(run)
        if hasattr(box, "stop"): box.stop()
        return True

    # Changing the person's file

    def _apply(self, run, n, by):
        f = next((f for f in run["fixes"] if f["n"] == n), None)
        if not f or f["result"] != "held": raise FileProblem("Only a fix that held up can go in your file.")
        if not run["file"]: raise FileProblem("This program isn’t in your folder. Copy the fix instead.")
        if run["applied"] and not run["applied"]["undone"]: raise FileProblem("A fix is already in. Undo it first.")
        old, after = self.folder.replace(run["file"], f["code"], run["_fingerprint"])
        run["applied"] = {"fix": n, "by": by, "at": now(), "undone": False}
        run["_old"], run["_after"] = base64.b64encode(old).decode(), after
        self._save(run)

    def apply(self, id, n):
        with self.lock:
            run = self.get(id)
            if not run: return None
            if run["state"] != "done": raise FileProblem("Wait until the test is done.")
            self._apply(run, n, "you")
            return run

    def undo(self, id):
        with self.lock:
            run = self.get(id)
            if not run: return None
            if not run["applied"] or run["applied"]["undone"]: raise FileProblem("There is nothing to undo.")
            self.folder.restore(run["file"], base64.b64decode(run["_old"]), run["_after"])
            run["applied"]["undone"] = True
            self._save(run)
            return run
