"""The local server, attacked the way a hostile website, another program or a curious person would."""
import http.client, json, re, threading, time
import pytest
from fakefix import server
from fakefix.demos import CODE, CRASH, WORKS
from fakefix.folder import Folder
from fakefix.runs import Runs
from conftest import Remembering as Local

PAGE = "<!doctype html><html><head><style>a{}</style><script>let x=1</script></head><body></body></html>"
RUN = {"kind": "find", "file": "price.c", "code": CODE, "crash": CRASH, "works": WORKS, "practice": "agree"}


@pytest.fixture
def web(tmp_path):
    (tmp_path / "files").mkdir(); (tmp_path / "files" / "price.c").write_text(CODE)
    folder = Folder(tmp_path / "files")
    app = server.App(PAGE, Runs(tmp_path / "runs", folder, Local), folder, lambda: {"docker": "ready"})
    threading.Thread(target=app.http.serve_forever, daemon=True).start()
    yield Browser(app)
    app.http.shutdown(); app.http.server_close()


class Browser:
    def __init__(self, app): self.app, self.cookie = app, None

    def ask(self, method, path, body=None, raw=None, drop=(), **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=10)
        h = {"Host": f"127.0.0.1:{self.app.port}"}
        if self.cookie: h["Cookie"] = self.cookie
        if method != "GET": h |= {"X-Fixed-Or-Not": "1", "Content-Type": "application/json"}
        h |= {k.replace("_", "-"): v for k, v in headers.items()}
        for d in drop: h.pop(d, None)
        c.request(method, path, raw if raw is not None else json.dumps(body or {}) if method == "POST" else None, h)
        r = c.getresponse(); data = r.read(); c.close()
        try: data = json.loads(data)
        except ValueError: data = data.decode()
        return r.status, data, r.headers

    def sign_in(self):
        path = "/" + self.app.new_link().split("/", 3)[3]
        status, _, h = self.ask("GET", path)
        assert status == 303
        self.cookie = h["Set-Cookie"].split(";")[0]
        return path, h


@pytest.fixture
def me(web): web.sign_in(); return web


def test_nothing_works_before_signing_in(web):
    for method, path in [("GET", "/api/status"), ("GET", "/api/runs"), ("GET", "/api/files/price.c"), ("POST", "/api/runs"), ("DELETE", "/api/runs/" + "0" * 16), ("GET", "/api/none")]:
        assert web.ask(method, path)[0] == 401
    status, page, _ = web.ask("GET", "/")
    assert status == 401 and "terminal" in page


def test_a_link_works_once_and_makes_a_locked_down_cookie(web):
    path, h = web.sign_in()
    assert all(x in h["Set-Cookie"] for x in ("HttpOnly", "SameSite=Strict", "Path=/")) and len(web.cookie) > 40
    assert web.ask("GET", "/")[0] == 200
    web.cookie = None
    assert web.ask("GET", path)[0] == 401
    assert web.ask("GET", "/open?code=")[0] == 401 and web.ask("GET", "/open?code=%C3%A9")[0] == 401


def test_a_new_link_replaces_the_old_one(web):
    old = web.app.new_link(); web.app.new_link()
    assert web.ask("GET", "/" + old.split("/", 3)[3])[0] == 401


def test_a_made_up_or_expired_session_is_refused(me, monkeypatch):
    good, me.cookie = me.cookie, f"{me.app.cookie}=guess"
    assert me.ask("GET", "/api/status")[0] == 401
    me.cookie = good
    assert me.ask("GET", "/api/status")[0] == 200
    now = time.monotonic()
    monkeypatch.setattr(server.time, "monotonic", lambda: now + server.SESSION_SECONDS + 5)
    assert me.ask("GET", "/api/status")[0] == 401


def test_another_website_cannot_use_the_session(me):
    for h in ({"Origin": "https://evil.example"}, {"Origin": "null"}, {"Sec-Fetch-Site": "cross-site"}, {"Sec-Fetch-Site": "same-site"}, {"Host": "evil.example"}, {"Host": f"evil.example:{me.app.port}"}):
        assert me.ask("POST", "/api/runs", RUN, **h)[0] == 403, h
        assert me.ask("GET", "/api/runs", **h)[0] == 403, h
    assert me.ask("POST", "/api/runs", RUN, drop=["X-Fixed-Or-Not"])[0] == 403
    assert me.ask("POST", "/api/runs", RUN, Content_Type="text/plain")[0] == 415
    assert me.app.runs.all() == []


def test_no_answer_ever_opens_the_door_to_other_sites(me):
    for method, path in [("GET", "/"), ("GET", "/api/status"), ("OPTIONS", "/api/runs"), ("GET", "/nope")]:
        assert not [k for k in me.ask(method, path)[2] if k.lower().startswith("access-control")]


def test_only_the_scripts_built_into_the_page_may_run(me):
    _, _, h = me.ask("GET", "/")
    csp = h["Content-Security-Policy"]
    assert "unsafe" not in csp and "default-src 'none'" in csp and "frame-ancestors 'none'" in csp and re.search(r"script-src 'sha256-[^']+';", csp)
    for path in ("/", "/api/status", "/api/nope"):
        h = me.ask("GET", path)[2]
        assert (h["X-Content-Type-Options"], h["X-Frame-Options"], h["Cache-Control"], h["Referrer-Policy"]) == ("nosniff", "DENY", "no-store", "no-referrer")


@pytest.mark.parametrize("change", [
    {"admin": True}, {"decision": {"kind": "apply"}}, {"id": "x"}, {"kind": "all"}, {"code": ""}, {"code": 5}, {"code": "x" * 40_001}, {"code": "a\0b"}, {"crash": "x" * 201},
    {"crash": "a\nb"}, {"crash": None}, {"ai": 5}, {"ai": -1}, {"ai": True}, {"ai": "2"}, {"auto": 1}, {"practice": "other"}, {"practice": []}, {"after": "../../x"}, {"fix": 3}, {"practice": None}, {"kind": "check"}])
def test_anything_unexpected_is_refused(me, change):
    assert me.ask("POST", "/api/runs", RUN | change)[0] == 400 and me.app.runs.all() == []


def test_odd_requests_get_a_clear_no(me):
    assert me.ask("POST", "/api/runs", raw="{")[0] == 400
    assert me.ask("POST", "/api/runs", raw="[" * 50_000)[0] == 400
    assert me.ask("POST", "/api/runs", raw="[]")[0] == 400
    assert me.ask("POST", "/api/runs", raw="", Content_Length=str(server.MAX_BODY + 1))[0] == 413
    assert me.ask("PUT", "/api/runs")[0] == 501


@pytest.mark.parametrize("path", ["/api/files/..%2F..%2Fsecret.c", "/api/files/%2Fetc%2Fpasswd", "/api/files/..", "/api/runs/..%2F..%2Fx", "/../../etc/passwd", "/api/runs/" + "g" * 16])
def test_paths_cannot_wander(me, path): assert me.ask("GET", path)[0] in (404, 409)


def test_requests_are_limited(me, monkeypatch):
    monkeypatch.setattr(server, "POSTS_PER_MINUTE", 3)
    assert [me.ask("DELETE", "/api/runs/" + "0" * 16)[0] for _ in range(5)] == [404] * 3 + [429] * 2


def test_problems_are_not_described_to_the_browser(me):
    def boom(): raise RuntimeError("/home/me/secret")
    me.app.status = boom
    status, body, _ = me.ask("GET", "/api/status")
    assert status == 500 and "secret" not in json.dumps(body)


def test_it_only_listens_on_this_computer(web): assert web.app.http.server_address[0] == "127.0.0.1"


def test_test_apply_undo_and_delete_through_the_api(me):
    status, run, _ = me.ask("POST", "/api/runs", RUN)
    assert status == 200 and not [k for k in run if k.startswith("_")]
    path = "/api/runs/" + run["id"]
    for _ in range(600):
        run = me.ask("GET", path)[1]
        if run["state"] != "working": break
        time.sleep(.05)
    assert run["state"] == "done"
    assert me.ask("POST", path + "/apply", {"fix": run["decision"]["pick"], "code": "evil"})[0] == 400
    assert me.ask("POST", path + "/apply", {"fix": 1})[0] == 409
    assert me.ask("POST", path + "/apply", {"fix": run["decision"]["pick"]})[1]["applied"]["by"] == "you"
    assert me.ask("GET", "/api/files/price.c")[1]["code"] != CODE
    assert me.ask("POST", path + "/undo")[1]["applied"]["undone"] is True
    assert me.ask("GET", "/api/files/price.c")[1]["code"] == CODE
    assert me.ask("DELETE", path)[0] == 200 and me.ask("GET", path)[0] == 404
