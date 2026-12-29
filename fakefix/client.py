"""The only code that touches the API key. Every model call goes through Client.chat().

Two makers of fixes are supported. Claude is the default. NVIDIA is a switch, set in limits.toml.
A key is only ever sent to that one maker's own address, and nowhere else.
"""
import json, os, subprocess, time, urllib.error, urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from .secrets import find_secrets, redact


class GuardrailError(Exception):
    """A limit or safety rule stopped the call. The message is safe to show."""


@dataclass
class Limits:
    requests_per_minute: int = 30
    requests_per_day: int = 300
    max_retries: int = 4
    max_output_tokens: int = 16384
    max_prompt_chars: int = 60000
    timeout_seconds: int = 300
    temperature: float = 0.6


@dataclass
class Reply:
    text: str
    tokens_in: int
    tokens_out: int
    cut_off: bool


class Claude:
    """Anthropic's Claude. The key goes only to api.anthropic.com."""
    name = "claude"
    label = "Claude"
    host = "api.anthropic.com"
    base_url = f"https://{host}"
    key_env = "ANTHROPIC_API_KEY"
    key_prefix = "sk-ant-"
    key_help = "Get a key at console.anthropic.com, then put it after ANTHROPIC_API_KEY= in .env"
    version = "2026-10-21"

    def auth(self, key):
        # A beta header lets a refused request fall back to another Claude model in the same call.
        return {"x-api-key": key, "anthropic-version": self.version, "anthropic-beta": "server-side-fallback-2026-07-01"}

    def chat(self, model, prompt, limits):
        return "/v1/messages", {
            "model": model, "max_tokens": limits.max_output_tokens,
            "messages": [{"role": "user", "content": prompt}],
            "output_config": {"effort": "high"}, "fallbacks": "default"}

    def reply(self, d):
        if d.get("stop_reason") == "refusal":
            raise GuardrailError("Claude declined to answer this one. Try your own fix, or a different program.")
        blocks = d.get("content")
        if not isinstance(blocks, list): raise GuardrailError("Claude sent an answer in an unexpected format.")
        text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        use = d.get("usage") or {}
        return Reply(text, use.get("input_tokens", 0), use.get("output_tokens", 0), d.get("stop_reason") == "max_tokens")

    def model_list(self, d): return sorted(m["id"] for m in d.get("data", []))
    models_path = "/v1/models"


class Nvidia:
    """NVIDIA's hosted models. The key goes only to integrate.api.nvidia.com."""
    name = "nvidia"
    label = "NVIDIA"
    host = "integrate.api.nvidia.com"
    base_url = f"https://{host}/v1"
    key_env = "NVIDIA_API_KEY"
    key_prefix = "nvapi-"
    key_help = "Get a free key at build.nvidia.com, then put it after NVIDIA_API_KEY= in .env"

    def auth(self, key): return {"Authorization": "Bearer " + key}

    def chat(self, model, prompt, limits):
        return "/chat/completions", {
            "model": model, "messages": [{"role": "user", "content": prompt}],
            "temperature": limits.temperature, "max_tokens": limits.max_output_tokens}

    def reply(self, d):
        try: choice = d["choices"][0]
        except (KeyError, IndexError, TypeError): raise GuardrailError("NVIDIA sent an answer in an unexpected format.") from None
        use = d.get("usage") or {}
        return Reply(choice["message"].get("content") or "", use.get("prompt_tokens", 0),
                     use.get("completion_tokens", 0), choice.get("finish_reason") == "length")

    def model_list(self, d): return sorted(m["id"] for m in d["data"])
    models_path = "/models"


PROVIDERS = {"claude": Claude, "nvidia": Nvidia}


def provider(name="claude"):
    maker = PROVIDERS.get(name)
    if not maker: raise GuardrailError(f"Unknown fix maker “{name}”. Use claude or nvidia in limits.toml.")
    return maker()


def load_key(root=".", maker=None):
    """Reads the key for one maker from the environment or .env, and checks it will not be uploaded."""
    maker = maker or Claude()
    root = Path(root)
    key, env = os.environ.get(maker.key_env, ""), root / ".env"
    from_env = bool(key)
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            field, _, value = line.partition("=")
            if field.strip() == maker.key_env: key = value.strip().strip("\"'")
    looks_real = key.startswith(maker.key_prefix) and len(key) >= 30
    if looks_real and not from_env and env.exists():
        in_git = subprocess.run(["git", "-C", str(root), "rev-parse"], capture_output=True).returncode == 0
        if in_git and subprocess.run(["git", "-C", str(root), "check-ignore", "-q", ".env"]).returncode != 0:
            raise GuardrailError("Git would upload .env. Add .env to .gitignore, then try again.")
        if os.name == "posix": env.chmod(0o600)
    if not looks_real:
        raise GuardrailError(f"No {maker.label} key found. {maker.key_help}")
    return key


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None  # a redirect would carry the key to another address


class Client:
    def __init__(self, key, limits, state_dir="results", base_url=None, sleep=time.sleep, _test_host=False, maker=None):
        self.maker = maker or Nvidia()
        base_url = base_url or self.maker.base_url
        url = urlparse(base_url)
        if not _test_host and (url.scheme, url.hostname) != ("https", self.maker.host):
            raise GuardrailError(f"The key may only be sent to https://{self.maker.host}")
        self._auth = lambda: self.maker.auth(key)  # a closure, so printing the client cannot show the key
        self.limits, self.base_url, self.sleep = limits, base_url.rstrip("/"), sleep
        self.dir = Path(state_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.recent = []
        self._open = urllib.request.build_opener(_NoRedirect).open

    def __repr__(self): return "Client(key hidden)"

    def used_today(self):
        try: d = json.loads((self.dir / "usage.json").read_text())
        except (OSError, ValueError): return 0
        return d.get("count", 0) if d.get("day") == str(date.today()) else 0

    def _admit(self):
        if (self.dir / "STOP").exists():
            raise GuardrailError(f"Stopped: delete {self.dir / 'STOP'} to allow calls again.")
        used = self.used_today()
        if used >= self.limits.requests_per_day:
            raise GuardrailError(f"Reached your daily limit of {self.limits.requests_per_day} calls. Run again tomorrow to continue.")
        now = time.monotonic()
        self.recent = [t for t in self.recent if now - t < 60]
        if len(self.recent) >= self.limits.requests_per_minute:
            self.sleep(60 - (now - self.recent[0]) + 0.5)
            self.recent.pop(0)
        self.recent.append(time.monotonic())
        # Counted before the call, so a crash cannot hide usage.
        (self.dir / "usage.json").write_text(json.dumps({"day": str(date.today()), "count": used + 1}))

    def _call(self, path, body=None):
        data = json.dumps(body).encode() if body else None
        for attempt in range(self.limits.max_retries + 1):
            self._admit()
            headers = {"Content-Type": "application/json", "Accept": "application/json", **self._auth()}
            req = urllib.request.Request(self.base_url + path, data, headers)
            wait = min(60, 5 * 2 ** attempt)
            try:
                with self._open(req, timeout=self.limits.timeout_seconds) as r: return json.load(r)
            except urllib.error.HTTPError as e:
                detail = redact(e.read(2000).decode("utf-8", "replace"))[:300]
                if e.code in (401, 403): raise GuardrailError(f"{self.maker.label} rejected the key ({e.code}). {self.maker.key_help}") from None
                if e.code != 429 and e.code < 500: raise GuardrailError(f"{self.maker.label} refused the request ({e.code}): {detail}") from None
                problem = f"error {e.code}"
                after = e.headers.get("Retry-After", "")
                if after.isdigit(): wait = min(300, int(after))
            except (OSError, ValueError) as e:
                problem = redact(str(e))[:200]
            if attempt < self.limits.max_retries: self.sleep(wait)
        raise GuardrailError(f"{self.maker.label} did not answer after {self.limits.max_retries + 1} tries ({problem}). Saved results are safe; run again to continue.")

    def models(self): return self.maker.model_list(self._call(self.maker.models_path))

    def chat(self, model, prompt):
        if find_secrets(prompt): raise GuardrailError("Not sent: the prompt contains something that looks like a secret.")
        if len(prompt) > self.limits.max_prompt_chars: raise GuardrailError("Not sent: the prompt is too long.")
        path, body = self.maker.chat(model, prompt, self.limits)
        return self.maker.reply(self._call(path, body))
