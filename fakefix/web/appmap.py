"""The map of an app: how to start it, how to sign up and log in, and what it keeps.

The reliable way is a small fixed-or-not.json file in the app, which this reads and checks.
When there is none, map_prompt() writes a plain request the person can paste into their own AI
tool to produce one. Nothing here runs the app.
"""
from pathlib import Path

SCHEMA = """{
  "name": "My app",                      // a short name
  "runtime": "python",                   // "python" or "node"
  "start": "python3 app.py",             // the command that starts it, run from the app folder
  "port": 8080,                          // the port it listens on
  "health": "/",                         // a path that answers 200 when it is up
  "signup": {"path": "/signup", "method": "POST", "fields": {"username": "", "password": ""}, "token_from": "token", "id_from": "id"},
  "login":  {"path": "/login",  "method": "POST", "fields": {"username": "", "password": ""}, "token_from": "token"},
  "auth":   {"type": "bearer", "header": "Authorization", "scheme": "Bearer "},
  "resources": [
    {"name": "note",
     "create": {"path": "/notes",      "method": "POST",   "fields": {"text": "MARKER"}},
     "read":   {"path": "/notes/{id}",  "method": "GET"},
     "list":   {"path": "/notes",       "method": "GET"},
     "delete": {"path": "/notes/{id}",  "method": "DELETE"},
     "id_from": "id", "owner_field": "owner"}
  ],
  "admin": [{"path": "/admin/users", "method": "GET"}]
}"""


class MapProblem(Exception):
    """Safe to show to the person."""


def normalize(raw):
    """Checks a map and fills in the small defaults. Raises MapProblem with a plain reason."""
    if not isinstance(raw, dict): raise MapProblem("The map must be a JSON object.")
    m = dict(raw)
    start = m.get("start")
    if not isinstance(start, str) or not start.strip(): raise MapProblem("The map needs a “start” command.")
    port = m.get("port", 8080)
    if not isinstance(port, int) or not (1 <= port <= 65535): raise MapProblem("The map needs a “port” between 1 and 65535.")
    if not (m.get("signup") or m.get("login")):
        raise MapProblem("The map needs a “signup” or a “login” step, so the check can act as a user.")
    m.setdefault("health", "/")
    m.setdefault("auth", {"type": "bearer", "header": "Authorization", "scheme": "Bearer "})
    res = m.get("resources") or []
    if not isinstance(res, list): raise MapProblem("“resources” must be a list.")
    for r in res:
        if not isinstance(r, dict) or "create" not in r:
            raise MapProblem("Each resource needs at least a “create” step.")
        r.setdefault("id_from", "id")
    m["resources"] = res
    m.setdefault("admin", m.get("admin") or [])
    return m


def tree(files):
    return "\n".join(sorted(files)[:120])


def map_prompt(files):
    """A request the person can paste into their own AI to get a fixed-or-not.json for their app."""
    return f"""Read this web app and write a fixed-or-not.json that describes how to drive it.

Use exactly this shape (comments are only to explain; real JSON has none):

{SCHEMA}

Rules:
- "start" is the exact command to run the app from its folder, and it must listen on 127.0.0.1 on "port".
- Only list endpoints that exist. Leave out any part you are unsure of.
- "MARKER" marks the field where a note's text goes, so the checker can plant and find a marker.
- Return only the JSON, nothing else.

The app's files:
{tree(files)}
"""
