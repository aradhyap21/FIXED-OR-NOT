"""The guardrails around the API key, tested against a fake NVIDIA server."""
import json, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import pytest
from fakefix.client import Claude, Client, GuardrailError, Limits, Nvidia, load_key, provider

KEY = "nvapi-" + "TESTONLY" * 6
CLAUDE_KEY = "sk-ant-" + "TESTONLY" * 6


@pytest.fixture
def server():
    state = {"replies": [], "seen": [], "headers": []}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def _go(self):
            body = self.rfile.read(int(self.headers.get("content-length") or 0))
            state["seen"].append((self.path, self.headers.get("authorization"), body))
            state["headers"].append({k.lower(): v for k, v in self.headers.items()})
            status, headers, payload = state["replies"].pop(0) if state["replies"] else (200, {}, ok("hi"))
            self.send_response(status)
            for k, v in headers.items(): self.send_header(k, v)
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode())
        do_POST = do_GET = _go

    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    state["root"] = f"http://127.0.0.1:{s.server_port}"
    state["url"] = state["root"] + "/v1"
    yield state
    s.shutdown()


def ok(text, reason="stop"):
    return {"choices": [{"message": {"content": text}, "finish_reason": reason}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5}}


def make(server, tmp_path, **kw):
    naps = []
    c = Client(KEY, Limits(**kw), state_dir=tmp_path, base_url=server["url"], sleep=naps.append, _test_host=True)
    return c, naps


def test_returns_text_and_token_use(server, tmp_path):
    c, _ = make(server, tmp_path)
    r = c.chat("m", "hello")
    assert (r.text, r.tokens_in, r.tokens_out, r.cut_off) == ("hi", 10, 5, False)


def test_marks_answers_that_were_cut_off(server, tmp_path):
    server["replies"] = [(200, {}, ok("half", "length"))]
    assert make(server, tmp_path)[0].chat("m", "x").cut_off


def test_key_never_appears_when_client_is_printed(server, tmp_path):
    c, _ = make(server, tmp_path)
    assert KEY not in repr(c) and KEY not in str(vars(c))


def test_key_is_removed_from_error_messages(server, tmp_path):
    server["replies"] = [(400, {}, {"error": f"bad key {KEY}"})]
    with pytest.raises(GuardrailError) as e: make(server, tmp_path)[0].chat("m", "x")
    assert KEY not in str(e.value)


def test_refuses_to_send_key_to_any_other_host(tmp_path):
    with pytest.raises(GuardrailError, match="only be sent to"):
        Client(KEY, Limits(), state_dir=tmp_path, base_url="https://evil.example/v1")


def test_does_not_follow_redirects_with_the_key(server, tmp_path):
    server["replies"] = [(302, {"Location": server["url"] + "/stolen"}, {})]
    with pytest.raises(GuardrailError): make(server, tmp_path)[0].chat("m", "x")
    assert len(server["seen"]) == 1


def test_refuses_prompt_that_contains_a_secret(server, tmp_path):
    with pytest.raises(GuardrailError, match="secret"): make(server, tmp_path)[0].chat("m", "use " + KEY)
    assert server["seen"] == []


def test_waits_as_long_as_the_server_asks_after_429(server, tmp_path):
    server["replies"] = [(429, {"Retry-After": "7"}, {}), (200, {}, ok("later"))]
    c, naps = make(server, tmp_path)
    assert c.chat("m", "x").text == "later" and 7 in naps


def test_stops_at_once_when_key_is_rejected(server, tmp_path):
    server["replies"] = [(401, {}, {})]
    with pytest.raises(GuardrailError, match="rejected"): make(server, tmp_path)[0].chat("m", "x")
    assert len(server["seen"]) == 1


def test_gives_up_after_the_retry_limit(server, tmp_path):
    server["replies"] = [(503, {}, {})] * 9
    with pytest.raises(GuardrailError): make(server, tmp_path, max_retries=2)[0].chat("m", "x")
    assert len(server["seen"]) == 3


def test_daily_limit_survives_a_restart(server, tmp_path):
    make(server, tmp_path, requests_per_day=2)[0].chat("m", "x")
    c, _ = make(server, tmp_path, requests_per_day=2)
    c.chat("m", "x")
    with pytest.raises(GuardrailError, match="daily"): c.chat("m", "x")
    assert len(server["seen"]) == 2


def test_retries_count_towards_the_daily_limit(server, tmp_path):
    server["replies"] = [(503, {}, {})] * 9
    with pytest.raises(GuardrailError, match="daily"): make(server, tmp_path, requests_per_day=2)[0].chat("m", "x")
    assert len(server["seen"]) == 2


def test_waits_when_the_minute_is_full(server, tmp_path):
    c, naps = make(server, tmp_path, requests_per_minute=2)
    for _ in range(3): c.chat("m", "x")
    assert any(50 < n <= 61 for n in naps)


def test_stop_file_blocks_every_call(server, tmp_path):
    (tmp_path / "STOP").touch()
    with pytest.raises(GuardrailError, match="STOP"): make(server, tmp_path)[0].chat("m", "x")
    assert server["seen"] == []


def test_refuses_a_huge_prompt(server, tmp_path):
    with pytest.raises(GuardrailError, match="too long"): make(server, tmp_path, max_prompt_chars=5)[0].chat("m", "123456")


def test_load_key_reads_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    (tmp_path / ".env").write_text(f'NVIDIA_API_KEY="{KEY}"\n')
    assert load_key(tmp_path, Nvidia()) == KEY


@pytest.mark.parametrize("text", ["", "NVIDIA_API_KEY=\n", "NVIDIA_API_KEY=your-key-here\n"])
def test_load_key_explains_a_missing_key(tmp_path, monkeypatch, text):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    (tmp_path / ".env").write_text(text)
    with pytest.raises(GuardrailError, match=".env"): load_key(tmp_path, Nvidia())


def test_load_key_refuses_when_git_would_upload_env(tmp_path, monkeypatch):
    import subprocess
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    (tmp_path / ".env").write_text(f"NVIDIA_API_KEY={KEY}\n")
    with pytest.raises(GuardrailError, match="gitignore"): load_key(tmp_path, Nvidia())


# Claude is the default fix maker. The key goes only to its own address, in a different header.

def ok_claude(text, stop="end_turn"):
    return {"content": [{"type": "text", "text": text}], "stop_reason": stop,
            "usage": {"input_tokens": 11, "output_tokens": 4}}


def make_claude(server, tmp_path, **kw):
    naps = []
    c = Client(CLAUDE_KEY, Limits(**kw), state_dir=tmp_path, base_url=server["root"], sleep=naps.append, _test_host=True, maker=Claude())
    return c, naps


def test_claude_returns_text_and_token_use(server, tmp_path):
    server["replies"] = [(200, {}, ok_claude("hi"))]
    r = make_claude(server, tmp_path)[0].chat("claude-opus-5-6", "hello")
    assert (r.text, r.tokens_in, r.tokens_out, r.cut_off) == ("hi", 11, 4, False)


def test_claude_marks_a_cut_off_answer(server, tmp_path):
    server["replies"] = [(200, {}, ok_claude("half", "max_tokens"))]
    assert make_claude(server, tmp_path)[0].chat("m", "x").cut_off


def test_claude_turns_a_refusal_into_a_safe_message(server, tmp_path):
    server["replies"] = [(200, {}, ok_claude("", "refusal"))]
    with pytest.raises(GuardrailError, match="declined"): make_claude(server, tmp_path)[0].chat("m", "x")


def test_claude_joins_several_text_blocks(server, tmp_path):
    server["replies"] = [(200, {}, {"content": [{"type": "text", "text": "a"}, {"type": "thinking", "thinking": "x"}, {"type": "text", "text": "b"}],
                                    "stop_reason": "end_turn", "usage": {}})]
    assert make_claude(server, tmp_path)[0].chat("m", "x").text == "ab"


def test_claude_sends_the_key_in_the_x_api_key_header(server, tmp_path):
    server["replies"] = [(200, {}, ok_claude("hi"))]
    make_claude(server, tmp_path)[0].chat("m", "x")
    h = server["headers"][-1]
    assert h.get("x-api-key") == CLAUDE_KEY and "authorization" not in h and h.get("anthropic-version")


def test_claude_refuses_to_send_key_to_any_other_host(tmp_path):
    with pytest.raises(GuardrailError, match="only be sent to"):
        Client(CLAUDE_KEY, Limits(), state_dir=tmp_path, base_url="https://evil.example", maker=Claude())


def test_claude_key_is_hidden_when_client_is_printed(server, tmp_path):
    c, _ = make_claude(server, tmp_path)
    assert CLAUDE_KEY not in repr(c) and CLAUDE_KEY not in str(vars(c))


def test_load_key_reads_the_claude_key(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    (tmp_path / ".env").write_text(f'ANTHROPIC_API_KEY="{CLAUDE_KEY}"\n')
    assert load_key(tmp_path, Claude()) == CLAUDE_KEY


def test_load_key_explains_a_missing_claude_key(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=\n")
    with pytest.raises(GuardrailError, match="Claude"): load_key(tmp_path, Claude())


def test_provider_names_map_to_makers():
    assert provider("claude").name == "claude" and provider("nvidia").name == "nvidia"
    with pytest.raises(GuardrailError): provider("something-else")
