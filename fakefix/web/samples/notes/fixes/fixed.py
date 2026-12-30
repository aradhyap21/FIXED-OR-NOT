"""The sample notes API with the holes closed. Fixed or Not uses this as a worked example of a
fix that holds up: every break the checker found now reads as safe, and the app still works."""
import json, secrets, sqlite3, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API_SECRET = os.environ.get("API_SECRET", "")  # the key is a setting now, not written in the code
DB = os.environ.get("NOTES_DB", "notes.db")
db = sqlite3.connect(DB, check_same_thread=False)
db.executescript("""
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, role TEXT);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, owner INTEGER, text TEXT);
""")


signed_in = {}  # random sign-in -> user id. A restart signs everyone out


def sign_in(user):
    token = secrets.token_urlsafe(32)  # can't be guessed from anyone else's
    signed_in[token] = user
    return token


def user_for(token):
    row = db.execute("SELECT id, username, role FROM users WHERE id=?", (signed_in.get(token),)).fetchone()
    return row and {"id": row[0], "username": row[1], "role": row[2]}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()  # no cross-site reads: the header that trusted any site is gone
        self.wfile.write(data)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        try: return json.loads(self.rfile.read(n) or "{}")
        except ValueError: return {}

    def token(self): return (self.headers.get("Authorization") or "").removeprefix("Bearer ")

    def do_POST(self):
        body = self.read_json()
        if self.path == "/signup":
            try:
                cur = db.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)",
                                 (body.get("username"), body.get("password"), "user"))  # the role is never taken from the request
                db.commit()
            except sqlite3.IntegrityError: return self.reply(409, {"error": "taken"})
            return self.reply(200, {"token": sign_in(cur.lastrowid), "id": cur.lastrowid, "role": "user"})
        if self.path == "/login":
            row = db.execute("SELECT id FROM users WHERE username=? AND password=?",  # the values go in safely
                             (body.get("username", ""), body.get("password", ""))).fetchone()
            if not row: return self.reply(401, {"error": "bad login"})
            return self.reply(200, {"token": sign_in(row[0])})
        if self.path == "/notes":
            me = user_for(self.token())
            if not me: return self.reply(401, {"error": "sign in"})
            cur = db.execute("INSERT INTO notes(owner,text) VALUES(?,?)", (me["id"], body.get("text", "")))
            db.commit()
            return self.reply(200, {"id": cur.lastrowid, "text": body.get("text", "")})
        self.reply(404, {"error": "no"})

    def do_GET(self):
        if self.path == "/": return self.reply(200, {"ok": True})
        if self.path == "/notes":
            me = user_for(self.token())
            if not me: return self.reply(401, {"error": "sign in"})
            rows = db.execute("SELECT id,text FROM notes WHERE owner=?", (me["id"],)).fetchall()
            return self.reply(200, {"notes": [{"id": r[0], "text": r[1]} for r in rows]})
        if self.path.startswith("/notes/"):
            me = user_for(self.token())
            if not me: return self.reply(401, {"error": "sign in"})
            row = db.execute("SELECT id,owner,text FROM notes WHERE id=?", (self.path[7:],)).fetchone()
            if not row or row[1] != me["id"]: return self.reply(404, {"error": "gone"})  # only your own note
            return self.reply(200, {"id": row[0], "text": row[2]})
        if self.path == "/admin/users":
            me = user_for(self.token())
            if not me or me["role"] != "admin": return self.reply(403, {"error": "staff only"})  # staff only now
            rows = db.execute("SELECT id,username,role FROM users").fetchall()
            return self.reply(200, {"users": [{"id": r[0], "username": r[1], "role": r[2]} for r in rows]})  # no passwords
        self.reply(404, {"error": "no"})

    def do_DELETE(self):
        if self.path.startswith("/notes/"):
            me = user_for(self.token())
            if not me: return self.reply(401, {"error": "sign in"})
            row = db.execute("SELECT owner FROM notes WHERE id=?", (self.path[7:],)).fetchone()
            if not row or row[0] != me["id"]: return self.reply(404, {"error": "gone"})  # only your own note
            db.execute("DELETE FROM notes WHERE id=?", (self.path[7:],)); db.commit()
            return self.reply(200, {"deleted": True})
        self.reply(404, {"error": "no"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
