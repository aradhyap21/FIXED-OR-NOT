"""The app on your own computer: serves the web page and a small JSON API, to this computer only.

Uses only Python's standard library. Every rule here is listed in SECURITY.md with the test that covers it.
"""
import base64, hashlib, hmac, json, re, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from .fixer import MAX_CODE, MAX_FIXES, MAX_LINE
from .folder import FileProblem
from .demos import DEMOS
from .runs import Busy
from .web import fixer as webfixer
from .web.appmap import MapProblem, map_prompt
from .web.folder import AppProblem
from .web.runs import MAX_FIXES as MAX_WEB_FIXES

MAX_BODY = 4 * MAX_CODE
SESSION_SECONDS = 12 * 3600
POSTS_PER_MINUTE = 60
HEADER = "X-Fixed-Or-Not"  # a custom header can't be added by another website without our permission, which we never give


class Refused(Exception):
    def __init__(self, status, text, field=None): super().__init__(text); self.status, self.field = status, field


def fields(body, spec):
    """Exactly these fields with exactly these types. Anything extra is refused, so nobody can set what we didn't offer."""
    if not isinstance(body, dict): raise Refused(400, "Send a JSON object.")
    if extra := set(body) - set(spec): raise Refused(400, f"Unknown field: {sorted(extra)[0][:40]}")
    out = {}
    for name, (test, default) in spec.items():
        value = body.get(name, default)
        if value is ...: raise Refused(400, f"Missing field: {name}", name)
        if value is not default and not test(value): raise Refused(400, f"That {name} can’t be used.", name)
        out[name] = value
    return out


def line(most, least=0): return lambda v: isinstance(v, str) and least <= len(v) <= most and v.isprintable()
def block(most): return lambda v: isinstance(v, str) and 1 <= len(v) <= most and "\0" not in v
def whole(low, high): return lambda v: type(v) is int and low <= v <= high
def one_of(*allowed): return lambda v: v in allowed
def yes_no(v): return type(v) is bool


NEW_RUN = {
    "kind": (one_of("find", "check"), ...), "file": (line(84, 1), None), "code": (block(MAX_CODE), ...), "crash": (line(MAX_LINE), ...),
    "works": (line(MAX_LINE), None), "fix": (block(MAX_CODE), None), "ai": (whole(0, MAX_FIXES), 0),
    "practice": (one_of(*DEMOS), None), "auto": (yes_no, False), "after": (line(16, 16), None)}

MAX_APP_PASTE = 4 * MAX_CODE
NEW_WEB_RUN = {
    "app": (line(64, 1), None), "source": (one_of("scan", "ai", "you", "example"), ...),
    "fix": (block(MAX_APP_PASTE), None), "ai": (whole(0, MAX_WEB_FIXES), 0), "auto": (yes_no, False)}


def content_policy(html):
    """Only the scripts and styles that were built into the page may run. Injected ones have a different hash."""
    hashes = lambda tag: " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(m.encode()).digest()).decode()}'"
                                  for m in re.findall(rf"<{tag}\b[^>]*>(.*?)</{tag}>", html, re.S)) or "'none'"
    return (f"default-src 'none'; script-src {hashes('script')}; style-src {hashes('style')}; img-src data:; font-src data:; "
            "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class App:
    def __init__(self, page, runs, folder, status, port=0, webruns=None, appfolder=None):
        self.page = page.encode("utf-8")
        self.policy = content_policy(page)
        self.runs, self.folder, self.status = runs, folder, status
        self.webruns, self.appfolder = webruns, appfolder
        self.sessions, self.codes, self.posts, self.lock = {}, {}, [], threading.Lock()
        app = self

        class Bound(Handler): pass
        Bound.app = app
        self.http = ThreadingHTTPServer(("127.0.0.1", port), Bound)
        self.http.daemon_threads = True
        self.port = self.http.server_port
        self.hosts = {f"127.0.0.1:{self.port}", f"localhost:{self.port}"}
        self.cookie = f"fixed_or_not_{self.port}"

    def new_link(self):
        """A link that signs in one browser, once."""
        code = secrets.token_urlsafe(32)
        with self.lock: self.codes = {code: time.monotonic() + SESSION_SECONDS}
        return f"http://127.0.0.1:{self.port}/open?code={code}"

    def use_code(self, code):
        with self.lock:
            hit = next((c for c in self.codes if hmac.compare_digest(c.encode(), code.encode())), None)
            if not hit or self.codes.pop(hit) < time.monotonic(): return None
            session = secrets.token_urlsafe(32)
            self.sessions[hashlib.sha256(session.encode()).hexdigest()] = time.monotonic() + SESSION_SECONDS
            return session

    def signed_in(self, session):
        if not session: return False
        with self.lock: return self.sessions.get(hashlib.sha256(session.encode()).hexdigest(), 0) > time.monotonic()

    def count_post(self):
        with self.lock:
            now = time.monotonic()
            self.posts = [t for t in self.posts if now - t < 60]
            if len(self.posts) >= POSTS_PER_MINUTE: raise Refused(429, "Too many requests. Wait a minute.")
            self.posts.append(now)


class Handler(BaseHTTPRequestHandler):
    app = None
    timeout = 30
    server_version, sys_version = "FixedOrNot", ""

    def log_message(self, *a): pass  # the sign-in link would end up in the log

    def _send(self, status, body=b"", kind="application/json; charset=utf-8", extra=()):
        if not isinstance(body, bytes): body = json.dumps(body).encode()
        self.send_response(status)
        for k, v in [("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                     ("X-Frame-Options", "DENY"), ("Referrer-Policy", "no-referrer"), ("Cross-Origin-Opener-Policy", "same-origin"),
                     ("Cross-Origin-Resource-Policy", "same-origin"), ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
                     *([] if any(k == "Content-Security-Policy" for k, _ in extra) else [("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")]), *extra]:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(body)

    def _session(self):
        try: jar = SimpleCookie(self.headers.get("Cookie", ""))
        except CookieError: return None
        return jar[self.app.cookie].value if self.app.cookie in jar else None

    def _guard(self, writes):
        """Every request passes here first."""
        # A hostile website can point its own name at this computer. The Host header gives it away.
        if self.headers.get("Host") not in self.app.hosts: raise Refused(403, "Wrong address.")
        origin = self.headers.get("Origin")
        if origin is not None and origin not in {f"http://{h}" for h in self.app.hosts}: raise Refused(403, "Requests from other sites are refused.")
        if self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none") and urlsplit(self.path).path != "/open": raise Refused(403, "Requests from other sites are refused.")
        if writes and self.headers.get(HEADER) != "1": raise Refused(403, "Requests from other sites are refused.")

    def _body(self):
        if self.headers.get("Transfer-Encoding"): raise Refused(411, "Send a Content-Length.")
        if self.headers.get_content_type() != "application/json": raise Refused(415, "Send JSON.")
        size = self.headers.get("Content-Length", "")
        if not size.isdigit(): raise Refused(411, "Send a Content-Length.")
        if int(size) > MAX_BODY: self.close_connection = True; raise Refused(413, "That is too long.")
        try: return json.loads(self.rfile.read(int(size)).decode("utf-8") or "{}")
        except (ValueError, RecursionError): raise Refused(400, "That isn’t valid JSON.") from None

    def _handle(self, method):
        try:
            self._guard(method != "GET")
            url = urlsplit(self.path)
            if method == "GET" and url.path == "/open": return self._open(url)
            signed_in = self.app.signed_in(self._session())
            if method == "GET" and url.path == "/":
                if not signed_in: return self._send(401, SIGN_IN, "text/html; charset=utf-8")
                return self._send(200, self.app.page, "text/html; charset=utf-8", [("Content-Security-Policy", self.app.policy)])
            if not signed_in: raise Refused(401, "Open the link shown in your terminal.")
            if method != "GET": self.app.count_post()
            self._send(200, self._api(method, url.path))
        except Refused as e: self._send(e.status, {"error": str(e), "field": e.field})
        except Busy as e: self._send(409, {"error": str(e), "field": None})
        except FileProblem as e: self._send(409, {"error": str(e), "field": "file"})
        except AppProblem as e: self._send(409, {"error": str(e), "field": "app"})
        except MapProblem as e: self._send(400, {"error": str(e), "field": "map"})
        except (BrokenPipeError, ConnectionResetError, TimeoutError): self.close_connection = True
        except Exception as e:
            print(f"Unexpected problem: {type(e).__name__}")
            self._send(500, {"error": "Something went wrong on our side.", "field": None})

    def _open(self, url):
        session = self.app.use_code(parse_qs(url.query).get("code", [""])[0])
        if not session:
            if self.app.signed_in(self._session()): return self._send(303, b"", extra=[("Location", "/")])
            return self._send(401, SIGN_IN, "text/html; charset=utf-8")
        self._send(303, b"", extra=[("Location", "/"), ("Set-Cookie", f"{self.app.cookie}={session}; HttpOnly; SameSite=Strict; Path=/; Max-Age={SESSION_SECONDS}")])

    def _api(self, method, path):
        runs, parts = self.app.runs, path.strip("/").split("/")

        def found(x):
            if not x: raise Refused(404, "Not found.")
            return x

        match method, parts:
            case "GET", ["api", "status"]: return self.app.status()
            case "GET", ["api", "files", name]:
                name = unquote(name)
                return {"name": name, "code": self.app.folder.read(name)[0]}
            case "GET", ["api", "runs"]: return {"runs": runs.all()}
            case "GET", ["api", "runs", id]: return found(runs.view(id))
            case "POST", ["api", "runs"]:
                b = fields(self._body(), NEW_RUN)
                if b["kind"] == "check" and (b["ai"] or b["practice"] or b["auto"] or not b["fix"]): raise Refused(400, "Paste the fix to check.", "fix")
                if not (b["fix"] or b["ai"] or b["practice"]): raise Refused(400, "Choose where the fixes come from.", "source")
                return runs.view(runs.start(**b))
            case "POST", ["api", "runs", id, "stop"]:
                fields(self._body(), {})
                found(runs.stop(id))
                return runs.view(id)
            case "POST", ["api", "runs", id, "apply"]:
                n = fields(self._body(), {"fix": (whole(1, MAX_FIXES + 1), ...)})["fix"]
                found(runs.apply(id, n))
                return runs.view(id)
            case "POST", ["api", "runs", id, "undo"]:
                fields(self._body(), {})
                found(runs.undo(id))
                return runs.view(id)
            case "DELETE", ["api", "runs", id]: return {"deleted": found(runs.delete(id))}
            case "GET", ["api", "apps"]:
                return {"apps": self.app.appfolder.apps() if self.app.appfolder else []}
            case "GET", ["api", "apps", name, "map-prompt"]:
                files = self.app.appfolder.read(unquote(name))[0]
                return {"prompt": map_prompt(files)}
            case "GET", ["api", "webruns"]: return {"runs": self._web().all()}
            case "GET", ["api", "webruns", id]: return found(self._web().view(id))
            case "POST", ["api", "webruns"]:
                b = fields(self._body(), NEW_WEB_RUN)
                return self._start_web(b)
            case "POST", ["api", "webruns", id, "stop"]:
                fields(self._body(), {}); found(self._web().stop(id)); return self._web().view(id)
            case "POST", ["api", "webruns", id, "apply"]:
                n = fields(self._body(), {"fix": (whole(1, MAX_WEB_FIXES + 1), ...)})["fix"]
                found(self._web().apply(id, n)); return self._web().view(id)
            case "POST", ["api", "webruns", id, "undo"]:
                fields(self._body(), {}); found(self._web().undo(id)); return self._web().view(id)
            case "DELETE", ["api", "webruns", id]: return {"deleted": found(self._web().delete(id))}
        raise Refused(404, "Not found.")

    def _web(self):
        if not self.app.webruns: raise Refused(404, "Not found.")
        return self.app.webruns

    def _start_web(self, b):
        web = self._web()
        if b["source"] == "example":
            return web.view(web.start(app=None, example=True))
        if not b["app"]: raise Refused(400, "Choose an app first.", "app")
        if b["source"] == "scan":
            return web.view(web.start(app=b["app"], scan=True))
        if b["source"] == "ai":
            return web.view(web.start(app=b["app"], ai=b["ai"] or 2, auto=b["auto"]))
        if not b["fix"]: raise Refused(400, "Paste your fixed files.", "fix")
        files = self.app.appfolder.read(b["app"])[0]
        changes = webfixer.parse_fix(b["fix"], files)
        if not changes: raise Refused(400, "No complete files found. Use a line “FILE: path” then the whole file.", "fix")
        return web.view(web.start(app=b["app"], fix=changes, auto=b["auto"]))

    def do_GET(self): self._handle("GET")
    def do_POST(self): self._handle("POST")
    def do_DELETE(self): self._handle("DELETE")


SIGN_IN = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Fixed or Not</title>
<h1>Open the link in your terminal</h1><p>Fixed or Not only opens from the link it prints when it starts. Each link works once.</p>
<p>No link? Run <code>python -m fakefix start</code> again.</p></html>""".encode()
