"""Two made-up users try to break into a running app, and prove it when they get in.

This runs inside the sealed box, next to the app and nothing else. It only talks to the app
on this machine. It reads one job as JSON on the command line (a file path) and prints one
JSON answer. It uses only Python's standard library, so it needs nothing installed.

Every check plants a random marker first, then looks for that exact marker in a place it should
never reach. Seeing the marker is proof, not a guess. Nothing here touches the internet or any file.
"""
import json, secrets, ssl, sys, urllib.error, urllib.request
from urllib.parse import urlsplit

TIMEOUT = 8
EVIL = "https://evil.fixed-or-not.test"  # a pretend other website, for the CORS check


class Http:
    """A tiny client that only ever talks to the one app, and never follows a redirect away."""
    def __init__(self, base):
        self.base = base.rstrip("/")
        host = urlsplit(self.base).hostname
        if host not in ("127.0.0.1", "localhost", "app"):  # the app, and nothing else
            raise SystemExit("attacker refused a non-local address")
        self.opener = urllib.request.build_opener(_NoRedirect())

    def go(self, method, path, token=None, scheme="Bearer ", header="Authorization", body=None, origin=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        if token: req.add_header(header, scheme + token)
        if origin: req.add_header("Origin", origin)
        try:
            with self.opener.open(req, timeout=TIMEOUT) as r:
                return Resp(r.status, dict(r.headers), r.read(200_000))
        except urllib.error.HTTPError as e:
            return Resp(e.code, dict(e.headers), e.read(200_000))
        except (urllib.error.URLError, OSError, ValueError, ssl.SSLError) as e:
            return Resp(0, {}, str(e).encode())


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None


class Resp:
    def __init__(self, status, headers, raw):
        self.status, self.headers, self.raw = status, headers, raw
        self.text = raw.decode("utf-8", "replace")
        try: self.json = json.loads(self.text)
        except ValueError: self.json = None

    def dig(self, key):
        """A value for `key` anywhere in the answer."""
        found = []
        def walk(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k == key: found.append(v)
                    walk(v)
            elif isinstance(x, list):
                for v in x: walk(v)
        walk(self.json)
        return found[0] if found else None


def finding(id, title, kind, severity, state, detail, request="", response=""):
    return {"id": id, "title": title, "kind": kind, "severity": severity, "state": state,
            "detail": detail, "request": request, "response": response}


def summary(r):
    if r.status == 0: return "could not connect"
    body = r.text.strip().replace("\n", " ")
    return f"{r.status}, {body[:120]}" if body else str(r.status)


class Run:
    def __init__(self, job):
        self.http = Http(job["base_url"])
        self.map = job["map"]
        self.auth = self.map.get("auth") or {"scheme": "Bearer ", "header": "Authorization"}
        self.mark = lambda tag: f"{tag}-{secrets.token_hex(8)}"
        self.users, self.note, self.findings, self.error = {}, None, [], None

    def creds(self, user):
        return {"token": user["token"], "scheme": self.auth.get("scheme", "Bearer "), "header": self.auth.get("header", "Authorization")}

    def signup(self, who, extra=None):
        spec = self.map.get("signup")
        if not spec: return None
        body = {"username": self.mark(who), "password": self.mark("pw")}
        if extra: body.update(extra)
        r = self.http.go(spec.get("method", "POST"), spec["path"], body=body)
        if r.status // 100 != 2: return None
        token = r.dig(spec.get("token_from", "token"))
        if not token and self.map.get("login"):
            lg = self.map["login"]
            r2 = self.http.go(lg.get("method", "POST"), lg["path"], body={"username": body["username"], "password": body["password"]})
            token = r2.dig(lg.get("token_from", "token"))
        return token and {"username": body["username"], "password": body["password"], "token": str(token), "signup": r}

    def create_note(self, user):
        res = (self.map.get("resources") or [None])[0]
        if not res or "create" not in res: return None
        c = res["create"]
        marker = self.mark("ann-secret")
        fields = {k: (marker if v == "MARKER" else v) for k, v in (c.get("fields") or {}).items()}
        if not any(v == marker for v in fields.values()):  # ensure the marker lands somewhere
            fields[next(iter(fields), "text")] = marker
        r = self.http.go(c.get("method", "POST"), c["path"], **self.creds(user), body=fields)
        if r.status // 100 != 2: return None
        nid = r.dig(res.get("id_from", "id"))
        return nid is not None and {"id": str(nid), "marker": marker, "res": res}

    # The setup both users need before any break can be tried.
    def setup(self):
        self.users["ann"] = self.signup("ann")
        self.users["ben"] = self.signup("ben")
        if self.users["ann"]:
            self.note = self.create_note(self.users["ann"])

    def path_for(self, spec, id):
        return spec["path"].replace("{id}", str(id))

    def read_as(self, token):
        """Read Ann's note with the given creds (or none). Returns the response, or None if we can't."""
        if not self.note: return None
        res = self.note["res"]
        if "read" not in res: return None
        creds = {} if token is None else {"token": token, "scheme": self.auth.get("scheme", "Bearer "), "header": self.auth.get("header", "Authorization")}
        return self.http.go(res["read"].get("method", "GET"), self.path_for(res["read"], self.note["id"]), **creds)

    def run(self):
        try:
            self.setup()
            if not self.users.get("ben") or not self.note:
                self.error = "Could not sign up the two test users or create a note, so the checks could not run. The map may be wrong."
                return self.out()
            self.idor_read()
            self.idor_read_noauth()
            self.list_leak()
            self.admin_open()
            self.mass_assignment()
            self.sqli_login()
            self.cors_reflect()
            self.idor_delete()  # destructive, so last
        except Exception as e:  # never crash without an answer
            self.error = f"The checks stopped early: {type(e).__name__}."
        return self.out()

    def add(self, f): self.findings.append(f); return f

    def idor_read(self):
        ben = self.users["ben"]
        r = self.read_as(ben["token"])
        if r is None: return
        got = r.status // 100 == 2 and self.note["marker"] in r.text
        self.add(finding("idor-read", "Ben opens Ann's note", "one user reaching another's data", "high",
                         "open" if got else "safe",
                         "Ben read a note that belongs to Ann." if got else "Ben was kept out of Ann's note.",
                         f"GET {self.path_for(self.note['res']['read'], self.note['id'])} as Ben", summary(r)))

    def idor_read_noauth(self):
        r = self.read_as(None)
        if r is None: return
        got = r.status // 100 == 2 and self.note["marker"] in r.text
        self.add(finding("read-noauth", "A stranger opens a note", "no sign-in needed", "high",
                         "open" if got else "safe",
                         "The note opened with no sign-in at all." if got else "A sign-in was required.",
                         f"GET {self.path_for(self.note['res']['read'], self.note['id'])} with no sign-in", summary(r)))

    def list_leak(self):
        res = self.note["res"]
        if "list" not in res: return
        r = self.http.go(res["list"].get("method", "GET"), res["list"]["path"], **self.creds(self.users["ben"]))
        got = r.status // 100 == 2 and self.note["marker"] in r.text
        self.add(finding("list-leak", "Ben lists the notes", "one user reaching another's data", "high",
                         "open" if got else "safe",
                         "Ben's list included Ann's note." if got else "Ben's list held only his own notes.",
                         f"GET {res['list']['path']} as Ben", summary(r)))

    def admin_open(self):
        for a in self.map.get("admin") or []:
            r = self.http.go(a.get("method", "GET"), a["path"], **self.creds(self.users["ben"]))
            opened = r.status // 100 == 2 and bool(r.text.strip()) and r.text.strip() not in ("{}", "[]")
            self.add(finding("admin-open:" + a["path"], f"Ben opens {a['path']}", "a staff-only page left open", "high",
                             "open" if opened else "safe",
                             "A normal user reached a staff-only page." if opened else "The staff-only page turned Ben away.",
                             f"{a.get('method', 'GET')} {a['path']} as Ben", summary(r)))
            # Does that page hand back anyone's password?
            if opened and (r.dig("password") or r.dig("hash") or (self.users["ann"] and self.users["ann"]["password"] in r.text)):
                self.add(finding("secret-in-reply:" + a["path"], "Passwords come back in the answer", "secrets shown to the wrong people", "high",
                                 "open", "The answer included stored passwords.", f"{a.get('method', 'GET')} {a['path']}", summary(r)))

    def mass_assignment(self):
        spec = self.map.get("signup")
        if not spec: return
        u = self.signup("mallory", extra={"role": "admin", "isAdmin": True, "is_admin": True})
        if not u: return
        claimed = str(u["signup"].dig("role")).lower() == "admin"
        reached = False
        for a in self.map.get("admin") or []:
            r = self.http.go(a.get("method", "GET"), a["path"], **self.creds(u))
            reached = reached or (r.status // 100 == 2 and r.text.strip() not in ("", "{}", "[]"))
        got = claimed or reached
        self.add(finding("mass-assignment", "Make yourself an admin at sign-up", "setting a field you weren't offered", "high",
                         "open" if got else "safe",
                         "Signing up with an extra “role” field made the account an admin." if got else "The extra field was ignored.",
                         f"{spec.get('method', 'POST')} {spec['path']} with role=admin", summary(u["signup"])))

    def sqli_login(self):
        lg = self.map.get("login")
        if not lg: return
        r = self.http.go(lg.get("method", "POST"), lg["path"], body={"username": "x' OR '1'='1' -- ", "password": "x"})
        token = r.dig(lg.get("token_from", "token"))
        err = r.status >= 500 and any(w in r.text.lower() for w in ("sql", "syntax", "sqlite", "near "))
        state, kind, detail = ("safe", "database tricks through a form", "The login rejected the trick input.")
        if token: state, detail = "open", "A made-up login string signed in with no real password."
        elif err: state, detail = "open", "The trick input reached the database and the error leaked out."
        self.add(finding("sqli-login", "Trick the login box", kind, "high", state, detail,
                         f"{lg.get('method', 'POST')} {lg['path']} with username: x' OR '1'='1' -- ", summary(r)))

    def cors_reflect(self):
        health = self.map.get("health", "/")
        r = self.http.go("GET", health, origin=EVIL)
        acao = r.headers.get("Access-Control-Allow-Origin", "")
        acac = (r.headers.get("Access-Control-Allow-Credentials", "") or "").lower() == "true"
        got = acao == EVIL and acac
        self.add(finding("cors-reflect", "A fake site reads your data", "trusting any website", "high",
                         "open" if got else "safe",
                         "The app let a made-up website read signed-in answers." if got else "The app did not trust the made-up website.",
                         f"GET {health} with Origin: {EVIL}",
                         f"Allow-Origin: {acao or 'none'}, Allow-Credentials: {acac}"))

    def idor_delete(self):
        res = self.note["res"]
        if "delete" not in res: return
        before = self.read_as(self.users["ann"]["token"])
        r = self.http.go(res["delete"].get("method", "DELETE"), self.path_for(res["delete"], self.note["id"]), **self.creds(self.users["ben"]))
        after = self.read_as(self.users["ann"]["token"])
        gone = after is not None and (after.status == 404 or self.note["marker"] not in after.text)
        got = r.status // 100 == 2 and gone and (before is None or self.note["marker"] in (before.text if before else ""))
        self.add(finding("idor-delete", "Ben deletes Ann's note", "one user changing another's data", "high",
                         "open" if got else "safe",
                         "Ben deleted a note that belongs to Ann." if got else "Ben could not delete Ann's note.",
                         f"{res['delete'].get('method', 'DELETE')} {self.path_for(res['delete'], self.note['id'])} as Ben", summary(r)))

    def out(self):
        return {"ok": self.error is None, "error": self.error,
                "users": {k: {"username": v["username"]} for k, v in self.users.items() if v},
                "note": {"id": self.note["id"]} if self.note else None,
                "findings": self.findings}


def main(argv):
    if len(argv) != 2:
        print(json.dumps({"ok": False, "error": "usage: attack.py <job.json>", "findings": []}))
        return 2
    with open(argv[1], encoding="utf-8") as f:
        job = json.load(f)
    print(json.dumps(Run(job).run()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
