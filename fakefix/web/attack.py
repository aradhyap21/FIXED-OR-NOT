"""Two made-up users try to break into a running app, and prove it when they get in.

This runs inside the sealed box, next to the app and nothing else. It only talks to the app
on this machine. It reads one job as JSON on the command line (a file path) and prints one
JSON answer. It uses only Python's standard library, so it needs nothing installed.

Every check plants a random marker first, then looks for that exact marker in a place it should
never reach. Seeing the marker is proof, not a guess. Being kept out only counts where Ann herself gets in, so
she tries first. What can't be tried is reported as "skipped", never as safe. Nothing here touches the internet or any file.
"""
import json, re, secrets, ssl, sys, urllib.error, urllib.request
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


def answered(r):
    """A real yes or no. A dropped line, a crash inside the app or "slow down" says nothing about being kept out."""
    return r.status != 0 and r.status < 500 and r.status != 429


def guesses(ben, ann_name):
    """What Ben would try after looking at his own sign-in: the numbers just before his, and Ann's name in place of his."""
    token, out = ben["token"], []
    for m in re.finditer(r"\d{1,9}", token):
        out += [token[:m.start()] + str(int(m[0]) - back).zfill(len(m[0]) if m[0][0] == "0" else 0) + token[m.end():] for back in (1, 2, 3) if int(m[0]) >= back]
    out = out[:12]
    if ben["username"] in token: out.append(token.replace(ben["username"], ann_name))
    return list(dict.fromkeys(out + ["1", ann_name]))


class Run:
    def __init__(self, job):
        self.http = Http(job["base_url"])
        self.map = job["map"]
        self.auth = self.map.get("auth") or {"scheme": "Bearer ", "header": "Authorization"}
        self.mark = lambda tag: f"{tag}-{secrets.token_hex(8)}"
        self.users, self.note, self.findings, self.works, self.error = {}, None, [], [], None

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

    def as_token(self, token):
        return {} if token is None else self.creds({"token": token})

    def read_as(self, token):
        """Read Ann's note with the given creds (or none). Returns the response, or None if we can't."""
        res = self.note["res"]
        if "read" not in res: return None
        return self.http.go(res["read"].get("method", "GET"), self.path_for(res["read"], self.note["id"]), **self.as_token(token))

    def list_as(self, token):
        res = self.note["res"]
        if "list" not in res: return None
        return self.http.go(res["list"].get("method", "GET"), res["list"]["path"], **self.as_token(token))

    def shows_note(self, r): return r is not None and r.status // 100 == 2 and self.note["marker"] in r.text

    def login(self, username, password):
        lg = self.map["login"]
        r = self.http.go(lg.get("method", "POST"), lg["path"], body={"username": username, "password": password})
        return r, r.dig(lg.get("token_from", "token")) if r.status // 100 == 2 else None

    # What Ann must be able to do in her own account. Being kept out only means something if the right person
    # gets in at the same address, and a fix that locks everyone out is not a fix.
    def work(self, id, title, ok):
        self.works.append({"id": id, "title": title, "ok": bool(ok)})
        return bool(ok)

    def try_as_ann(self):
        ann = self.users["ann"]
        if self.map.get("login"):
            token = self.login(ann["username"], ann["password"])[1]
            if self.work("own-login", "sign in with her own password", token): ann["token"] = str(token)  # some apps end the older session
        if "read" in self.note["res"]: self.work("own-read", "open her own note", self.shows_note(self.read_as(ann["token"])))
        if "list" in self.note["res"]: self.work("own-list", "see her note in her list", self.shows_note(self.list_as(ann["token"])))

    def can(self, id): return any(w["ok"] for w in self.works if w["id"] == id)

    def run(self):
        try:
            self.setup()
            if not self.users.get("ben") or not self.note:
                self.error = "Could not sign up the two test users or create a note, so the checks could not run. The map may be wrong."
                return self.out()
            self.try_as_ann()
            self.idor_read()
            self.idor_read_noauth()
            self.list_leak()
            self.guess_token()
            self.admin_open()
            self.mass_assignment()
            self.cors_reflect()
            self.idor_delete()  # destructive, so after everything that needs the note
            self.sqli_login()
        except Exception as e:  # never crash without an answer
            self.error = f"The checks stopped early: {type(e).__name__}."
        return self.out()

    def judge(self, got, r, id, title, kind, yes, no, request, cannot=""):
        """open needs proof. safe needs a real answer from an address that works. Anything else was not tested."""
        if got: state, detail = "open", yes
        elif cannot: state, detail = "skipped", cannot
        elif not answered(r): state, detail = "skipped", "The app gave no proper answer, so this proves nothing."
        else: state, detail = "safe", no
        self.findings.append(finding(id, title, kind, "high", state, detail, request, summary(r)))
        return state

    def idor_read(self):
        r = self.read_as(self.users["ben"]["token"])
        if r is None: return
        self.judge(self.shows_note(r), r, "idor-read", "Ben opens Ann's note", "one user reaching another's data",
                   "Ben read a note that belongs to Ann.", "Ben was kept out of Ann's note.",
                   f"GET {self.path_for(self.note['res']['read'], self.note['id'])} as Ben", self.no_read())

    def no_read(self): return "" if self.can("own-read") else "Ann couldn't open her own note either, so this proves nothing."

    def idor_read_noauth(self):
        r = self.read_as(None)
        if r is None: return
        self.judge(self.shows_note(r), r, "read-noauth", "A stranger opens a note", "no sign-in needed",
                   "The note opened with no sign-in at all.", "A sign-in was required.",
                   f"GET {self.path_for(self.note['res']['read'], self.note['id'])} with no sign-in", self.no_read())

    def list_leak(self):
        r = self.list_as(self.users["ben"]["token"])
        if r is None: return
        self.judge(self.shows_note(r), r, "list-leak", "Ben lists the notes", "one user reaching another's data",
                   "Ben's list included Ann's note.", "Ben's list held only his own notes.",
                   f"GET {self.note['res']['list']['path']} as Ben", "" if self.can("own-list") else "Ann's own list didn't show her note, so this proves nothing.")

    def guess_token(self):
        """Ben looks at his own sign-in and guesses Ann's. It only counts where a made-up sign-in is refused."""
        way = next(((go, spec) for id, go, spec in (("own-list", self.list_as, "list"), ("own-read", self.read_as, "read"))
                    if self.can(id) and not self.shows_note(go(self.mark("nobody")))), None)
        args = ("token-guess", "Ben guesses Ann's sign-in", "sign-ins that can be guessed", "Ben changed his own sign-in a little and became Ann.", "None of Ben's guesses worked.")
        if not way:
            r = Resp(0, {}, b"")
            return self.judge(False, r, *args, "", "There was no page that only Ann can open, so a guess proves nothing.")
        go, spec = way
        where = f"GET {self.path_for(self.note['res'][spec], self.note['id'])} as Ben, with "
        last, unanswered = None, None
        for token in guesses(self.users["ben"], self.users["ann"]["username"]):
            last = go(token)
            if self.shows_note(last): return self.judge(True, last, *args, where + f"the sign-in {token[:60]} instead of {self.users['ben']['token'][:60]}")
            if not answered(last): unanswered = last
        self.judge(False, unanswered or last, *args, where + "a changed sign-in")

    def admin_open(self):
        for a in self.map.get("admin") or []:
            r = self.http.go(a.get("method", "GET"), a["path"], **self.creds(self.users["ben"]))
            opened = r.status // 100 == 2 and bool(r.text.strip()) and r.text.strip() not in ("{}", "[]")
            asked = f"{a.get('method', 'GET')} {a['path']} as Ben"
            # "Not found" is a fine way to turn Ben away, but only from a page we have seen there before.
            missing = "Nothing was found at this address. Check it in the map." if r.status == 404 and a["path"] not in self.map.get("proven", []) else ""
            state = self.judge(opened, r, "admin-open:" + a["path"], f"Ben opens {a['path']}", "a staff-only page left open",
                               "A normal user reached a staff-only page.", "The staff-only page turned Ben away.", asked, missing)
            # Does that page hand back anyone's password?
            leaks = opened and (r.dig("password") or r.dig("hash") or self.users["ann"]["password"] in r.text)
            self.judge(leaks, r, "secret-in-reply:" + a["path"], "Passwords come back in the answer", "secrets shown to the wrong people",
                       "The answer included stored passwords.", "No passwords came back.", asked, "The page couldn't be tested." if state == "skipped" else "")

    def mass_assignment(self):
        spec = self.map.get("signup")
        if not spec: return
        r = self.http.go(spec.get("method", "POST"), spec["path"], body={"username": self.mark("mallory"), "password": self.mark("pw"), "role": "admin", "isAdmin": True, "is_admin": True})
        made, token = r.status // 100 == 2, r.dig(spec.get("token_from", "token"))
        got = made and str(r.dig("role")).lower() == "admin"
        if made and token:
            for a in self.map.get("admin") or []:
                page = self.http.go(a.get("method", "GET"), a["path"], **self.as_token(str(token)))
                got = got or (page.status // 100 == 2 and page.text.strip() not in ("", "{}", "[]"))
        self.judge(got, r, "mass-assignment", "Make yourself an admin at sign-up", "setting a field you weren't offered",
                   "Signing up with an extra “role” field made the account an admin.", "The extra field was ignored." if made else "The sign-up with an extra field was refused.",
                   f"{spec.get('method', 'POST')} {spec['path']} with role=admin")

    def sqli_login(self):
        lg = self.map.get("login")
        if not lg: return
        r, token = self.login("x' OR '1'='1' -- ", "x")
        err = r.status >= 500 and any(w in r.text.lower() for w in ("sql", "syntax", "sqlite", "near "))
        self.judge(token or err, r, "sqli-login", "Trick the login box", "database tricks through a form",
                   "A made-up login string signed in with no real password." if token else "The trick input reached the database and the error leaked out.",
                   "The login rejected the trick input.", f"{lg.get('method', 'POST')} {lg['path']} with username: x' OR '1'='1' -- ",
                   "" if self.can("own-login") else "Ann couldn't sign in with her own password, so this proves nothing.")

    def cors_reflect(self):
        health = self.map.get("health", "/")
        r = self.http.go("GET", health, origin=EVIL)
        acao = r.headers.get("Access-Control-Allow-Origin", "")
        acac = (r.headers.get("Access-Control-Allow-Credentials", "") or "").lower() == "true"
        self.judge(acao == EVIL and acac, r, "cors-reflect", "A fake site reads your data", "trusting any website",
                   "The app let a made-up website read signed-in answers.", "The app did not trust the made-up website.", f"GET {health} with Origin: {EVIL}")
        if r.status: self.findings[-1]["response"] = f"Allow-Origin: {acao or 'none'}, Allow-Credentials: {acac}"

    def gone(self):
        """Whether Ann's note is gone. None if the app's answer doesn't settle it."""
        r = self.read_as(self.users["ann"]["token"])
        if self.shows_note(r): return False
        return True if r is not None and (r.status in (404, 410) or r.status // 100 == 2) else None

    def idor_delete(self):
        res = self.note["res"]
        if "delete" not in res: return
        path, method, there = self.path_for(res["delete"], self.note["id"]), res["delete"].get("method", "DELETE"), self.gone() is False
        r = self.http.go(method, path, **self.creds(self.users["ben"]))
        got = there and self.gone()
        cannot = "" if there else "We couldn't see Ann's note before Ben tried, so this proves nothing."
        if there and not got:  # Ben failed. Ann must still be able to do it herself
            self.http.go(method, path, **self.creds(self.users["ann"]))
            if not self.work("own-delete", "delete her own note", self.gone()): cannot = "Ann couldn't delete her own note either, so this proves nothing."
        self.judge(got, r, "idor-delete", "Ben deletes Ann's note", "one user changing another's data",
                   "Ben deleted a note that belongs to Ann.", "Ben could not delete Ann's note.", f"{method} {path} as Ben", cannot)

    def out(self):
        return {"ok": self.error is None, "error": self.error,
                "users": {k: {"username": v["username"]} for k, v in self.users.items() if v},
                "note": {"id": self.note["id"]} if self.note else None,
                "works": self.works, "findings": self.findings}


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
