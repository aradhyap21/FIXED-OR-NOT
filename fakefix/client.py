"""The only code that touches the API key. Every model call goes through Client.chat()."""
import json, os, subprocess, time, urllib.error, urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from .secrets import find_secrets, redact

HOST = "integrate.api.nvidia.com"
BASE_URL = f"https://{HOST}/v1"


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


def load_key(root="."):
    root = Path(root)
    key, env = os.environ.get("NVIDIA_API_KEY", ""), root / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "NVIDIA_API_KEY": key = value.strip().strip("\"'")
        if key.startswith("nvapi-"):
            in_git = subprocess.run(["git", "-C", str(root), "rev-parse"], capture_output=True).returncode == 0
            if in_git and subprocess.run(["git", "-C", str(root), "check-ignore", "-q", ".env"]).returncode != 0:
                raise GuardrailError("Git would upload .env. Add .env to .gitignore, then try again.")
            if os.name == "posix": env.chmod(0o600)
    if not key.startswith("nvapi-") or len(key) < 30:
        raise GuardrailError("No NVIDIA key found. Copy .env.example to .env and put your key after NVIDIA_API_KEY=")
    return key


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None  # a redirect would carry the key to another address


class Client:
    def __init__(self, key, limits, state_dir="results", base_url=BASE_URL, sleep=time.sleep, _test_host=False):
        url = urlparse(base_url)
        if not _test_host and (url.scheme, url.hostname) != ("https", HOST):
            raise GuardrailError(f"The key may only be sent to https://{HOST}")
        self._auth = lambda: "Bearer " + key  # a closure, so printing the client cannot show the key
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
            req = urllib.request.Request(self.base_url + path, data, {
                "Authorization": self._auth(), "Content-Type": "application/json", "Accept": "application/json"})
            wait = min(60, 5 * 2 ** attempt)
            try:
                with self._open(req, timeout=self.limits.timeout_seconds) as r: return json.load(r)
            except urllib.error.HTTPError as e:
                detail = redact(e.read(2000).decode("utf-8", "replace"))[:300]
                if e.code in (401, 403): raise GuardrailError(f"NVIDIA rejected the key ({e.code}). Create a new one on build.nvidia.com.") from None
                if e.code != 429 and e.code < 500: raise GuardrailError(f"NVIDIA refused the request ({e.code}): {detail}") from None
                problem = f"error {e.code}"
                after = e.headers.get("Retry-After", "")
                if after.isdigit(): wait = min(300, int(after))
            except (OSError, ValueError) as e:
                problem = redact(str(e))[:200]
            if attempt < self.limits.max_retries: self.sleep(wait)
        raise GuardrailError(f"NVIDIA did not answer after {self.limits.max_retries + 1} tries ({problem}). Saved results are safe; run again to continue.")

    def models(self): return sorted(m["id"] for m in self._call("/models")["data"])

    def chat(self, model, prompt):
        if find_secrets(prompt): raise GuardrailError("Not sent: the prompt contains something that looks like a secret.")
        if len(prompt) > self.limits.max_prompt_chars: raise GuardrailError("Not sent: the prompt is too long.")
        d = self._call("/chat/completions", {
            "model": model, "messages": [{"role": "user", "content": prompt}],
            "temperature": self.limits.temperature, "max_tokens": self.limits.max_output_tokens})
        try: choice = d["choices"][0]
        except (KeyError, IndexError, TypeError): raise GuardrailError("NVIDIA sent an answer in an unexpected format.") from None
        use = d.get("usage") or {}
        return Reply(choice["message"].get("content") or "", use.get("prompt_tokens", 0),
                     use.get("completion_tokens", 0), choice.get("finish_reason") == "length")
