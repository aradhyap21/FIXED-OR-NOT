"""Runs one web-app check at a time in the background, saves what happened, and puts a fix in place.

The shape mirrors the program checker: baseline first, then each fix on its own sealed copy, then a
decision. A fix only goes into the person's files when they ask, or when two different fixes agree.
"""
import base64, json, os, re, secrets, threading
from datetime import datetime, timezone
from pathlib import Path
from ..client import GuardrailError
from ..secrets import redact
from . import fixer
from .appmap import MapProblem, normalize
from .folder import AppProblem
from .sandbox import WebSandboxError
from .webdemos import example_fixes, sample_files, sample_map

RUN_ID = re.compile(r"[0-9a-f]{16}")
KEEP = 50
MAX_FIXES = 4


class Busy(Exception): pass


def now(): return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def blank_fix(n, source):
    return {"n": n, "source": source, "state": "waiting", "result": None, "detail": "", "closed": [], "still": [],
            "opened": [], "diff": [], "size": 0, "files": [], "changes": {}}


PRIVATE = {"_map", "_files", "_fingerprint", "_after", "_backup", "_stop"}


def public(run):
    clean = lambda d: {k: v for k, v in d.items() if k not in PRIVATE}
    return clean(run) | {"fixes": [clean(f) for f in run["fixes"]]}


class WebRuns:
    def __init__(self, where, folder, make_sandbox, make_ai=None):
        self.dir, self.folder, self.make_sandbox, self.make_ai = Path(where), folder, make_sandbox, make_ai
        self.dir.mkdir(parents=True, exist_ok=True)
        if os.name == "posix": self.dir.chmod(0o700)
        self.lock, self.live, self.sandbox = threading.RLock(), None, None
        for p in self.dir.glob("*.json"):
            r = self._load(p.stem)
            if r and r["state"] == "working": r["state"] = "stopped"; self._save(r)

    def _file(self, id):
        if not isinstance(id, str) or not RUN_ID.fullmatch(id): return None
        return self.dir / f"{id}.json"

    def _load(self, id):
        p = self._file(id)
        try: return json.loads(p.read_text(encoding="utf-8")) if p else None
        except (OSError, ValueError): return None

    def _save(self, run):
        p = self._file(run["id"])
        body = public(run)
        fd = os.open(p.with_suffix(".tmp"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(body | self._kept(run), f)
        p.with_suffix(".tmp").replace(p)

    @staticmethod
    def _kept(run):
        """The few private fields worth keeping on disk, so a fix can still be undone after a restart."""
        return {k: run[k] for k in ("_fingerprint", "_after", "_backup") if run.get(k) is not None}

    def get(self, id):
        with self.lock:
            if self.live and self.live["id"] == id: return self.live
            return self._load(id)

    def view(self, id):
        with self.lock:
            run = self.get(id)
            return json.loads(json.dumps(public(run))) if run else None

    def all(self):
        with self.lock:
            rows = [r for p in self.dir.glob("*.json") if (r := self.get(p.stem))]
        rows.sort(key=lambda r: (r["created"], r["id"]), reverse=True)
        out = []
        for r in rows:
            b = r.get("baseline") or {}
            out.append({"id": r["id"], "app": r["app"], "created": r["created"], "state": r["state"],
                        "open": len(b.get("open") or []), "skipped": sum(f["state"] == "skipped" for f in b.get("findings") or []), "held": sum(f["result"] == "held" for f in r["fixes"]),
                        "decision": (r["decision"] or {}).get("kind"),
                        "applied": bool(r["applied"] and not r["applied"]["undone"])})
        return out

    def delete(self, id):
        with self.lock:
            if self.live and self.live["id"] == id: raise Busy("Stop this check before you delete it.")
            p = self._file(id)
            if not p or not p.exists(): return False
            p.unlink()
            return True

    def _trim(self):
        for row in self.all()[KEEP:]:
            if not row["applied"] and row["state"] != "working": self.delete(row["id"])

    # Starting a check

    def start(self, *, app, ai=0, fix=None, example=False, auto=False, scan=False):
        with self.lock:
            if self.live: raise Busy("Another check is running. Wait for it, or stop it.")
            if example:
                files, app_map, fingerprint, app = sample_files(), sample_map(), None, None
            else:
                files, fingerprint = self.folder.read(app)
                app_map = self.folder.map_for(app)
                if not app_map: raise MapProblem("This app has no fixed-or-not.json yet. Add one, or copy the prompt to make it.")
                app_map = normalize(app_map)
            sources = (["example", "example"] if example else (["you"] if fix else []) + ["ai"] * ai)
            if not sources and not scan: raise MapProblem("Choose where the fixes come from.")
            run = {"id": secrets.token_hex(8), "created": now(), "state": "working", "step": "attacking", "error": None,
                   "app": app, "example": bool(example), "model": None, "auto": bool(auto and not example), "decision": None, "applied": None,
                   "baseline": None, "fixes": [blank_fix(i, s) for i, s in enumerate(sources, 1)],
                   "_map": app_map, "_files": files, "_fingerprint": fingerprint, "_stop": False}
            self.live, self.sandbox = run, self.make_sandbox()
            self._save(run)
        given = example_fixes() if example else ([{"source": "you", "changes": fix}] if fix else [])
        threading.Thread(target=self._work, args=(run, given), daemon=True).start()
        return run["id"]

    def _work(self, run, given):
        try:
            base = fixer.baseline(run["_files"], run["_map"], self.sandbox, seed=run["id"][:8])
            with self.lock:
                run["baseline"], run["step"] = base.public(), "fixing"
            ai = None
            for f in list(run["fixes"]):
                if run["_stop"]: return
                try:
                    if f["source"] == "ai":
                        f["state"] = "asking"
                        ai = ai or self._connect(run)
                        changes = self._ask(ai, base)
                    else:
                        changes = given[f["n"] - 1]["changes"]
                except GuardrailError as e:
                    tested = [g for g in run["fixes"] if g["state"] == "done"]
                    if not tested: raise
                    with self.lock:
                        run["fixes"], run["error"] = tested, {"field": "ai", "text": redact(str(e))}
                    break
                if run["_stop"]: return
                f["state"] = "testing"
                result = fixer.try_fix(base, changes, self.sandbox, seed=run["id"][:8] + str(f["n"]))
                with self.lock:
                    f.update(result, state="done", files=sorted(result["changes"]))
            with self.lock:
                if run["_stop"]: return
                run["decision"] = (fixer.decide(base, run["fixes"]) if run["fixes"]
                                   else {"kind": "scan", "why": None, "pick": None, "groups": []})
                if run["auto"] and run["decision"]["kind"] == "apply":
                    try: self._apply(run, run["decision"]["pick"], "auto")
                    except AppProblem as e: run["error"] = {"field": "file", "text": str(e)}
                run["state"] = "done"
        except (fixer.WebFixError, MapProblem) as e: self._fail(run, "map", str(e))
        except WebSandboxError as e: self._fail(run, "sandbox", redact(str(e)))
        except GuardrailError as e: self._fail(run, "ai", redact(str(e)))
        except Exception as e:
            print(f"Unexpected problem: {type(e).__name__}: {redact(str(e))[:300]}")
            self._fail(run, "app", "Something went wrong on our side. The terminal has the details.")
        finally:
            with self.lock:
                if not run["_stop"]:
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
    def _ask(ai, base):
        client, model = ai
        open_findings = [f for f in base.findings if f["state"] == "open"]
        tag = "app-" + secrets.token_hex(6)
        reply = client.chat(model, fixer.make_fix_prompt(base.files, open_findings, tag))
        if reply.cut_off: raise GuardrailError("The AI’s answer was cut off. Raise max_output_tokens in limits.toml.")
        changes = fixer.parse_fix(reply.text, base.files)
        if not changes: raise GuardrailError("The AI’s answer had no complete files in it.")
        return changes

    def stop(self, id):
        with self.lock:
            run = self.live
            if not run or run["id"] != id: return False
            run["_stop"], run["state"], box = True, "stopped", self.sandbox
            self.live = self.sandbox = None
            self._save(run)
        if hasattr(box, "stop"): box.stop()
        return True

    # Changing the person's files

    def _apply(self, run, n, by):
        f = next((f for f in run["fixes"] if f["n"] == n), None)
        if not f or f["result"] != "held": raise AppProblem("Only a fix that held up can go into your app.")
        if run.get("example") or run["app"] is None: raise AppProblem("This is the example app. Copy the fix instead.")
        if run["applied"] and not run["applied"]["undone"]: raise AppProblem("A fix is already in. Undo it first.")
        backup, after = self.folder.replace(run["app"], f["changes"], run["_fingerprint"])
        run["applied"] = {"fix": n, "by": by, "at": now(), "undone": False}
        run["_backup"] = {rel: base64.b64encode(data).decode() for rel, data in backup.items()}
        run["_after"] = after
        self._save(run)

    def apply(self, id, n):
        with self.lock:
            run = self.get(id)
            if not run: return None
            if run["state"] != "done": raise AppProblem("Wait until the check is done.")
            self._apply(run, n, "you")
            return run

    def undo(self, id):
        with self.lock:
            run = self.get(id)
            if not run: return None
            if not run["applied"] or run["applied"]["undone"]: raise AppProblem("There is nothing to undo.")
            backup = {rel: base64.b64decode(b) for rel, b in (run.get("_backup") or {}).items()}
            self.folder.restore(run["app"], backup, run["_after"])
            run["applied"]["undone"] = True
            self._save(run)
            return run
