"""The sample notes API, fixed another way: the database only ever hands over rows the person may see."""
import hashlib, hmac, json, secrets, sqlite3, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API_SECRET = os.environ.get("API_SECRET")
SITES = set(os.environ.get("ALLOWED_SITES", "").split())  # the only other websites that may read answers
DB = os.environ.get("NOTES_DB", "notes.db")
db = sqlite3.connect(DB, check_same_thread=False)
db.executescript("""
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, role TEXT NOT NULL DEFAULT 'user');
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, owner INTEGER, text TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user INTEGER NOT NULL);
""")


def scramble(token): return hashlib.sha256(token.encode()).hexdigest()  # a leaked database doesn't leak sign-ins


def sign_in(user):
    token = secrets.token_hex(32)
    db.execute("INSERT INTO sessions(token,user) VALUES(?,?)", (scramble(token), user))
    db.commit()
    return token


def user_for(token):
    row = db.execute("SELECT id, username, role FROM users WHERE id=(SELECT user FROM sessions WHERE token=?)", (scramble(token),)).fetchone()
    return row and {"id": row[0], "username": row[1], "role": row[2]}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def reply(self, code, body, origin=None):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        if origin in SITES:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Credentials", "true")
        self.end_headers()
        self.wfile.write(data)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        try: return json.loads(self.rfile.read(n) or "{}")
        except ValueError: return {}

    def token(self): return (self.headers.get("Authorization") or "").removeprefix("Bearer ")

    def do_POST(self):
        body, origin = self.read_json(), self.headers.get("Origin")
        if self.path == "/signup":
            try:
                cur = db.execute("INSERT INTO users(username,password) VALUES(?,?)",
                                 (body.get("username"), body.get("password")))
                db.commit()
            except sqlite3.IntegrityError: return self.reply(409, {"error": "taken"}, origin)
            return self.reply(200, {"token": sign_in(cur.lastrowid), "id": cur.lastrowid, "role": "user"}, origin)
        if self.path == "/login":
            row = db.execute("SELECT id, password FROM users WHERE username=?", (str(body.get("username", "")),)).fetchone()
            if row and not hmac.compare_digest(str(row[1]).encode(), str(body.get("password", "")).encode()): row = None
            if not row: return self.reply(401, {"error": "bad login"}, origin)
            return self.reply(200, {"token": sign_in(row[0])}, origin)
        if self.path == "/notes":
            me = user_for(self.token())
            if not me: return self.reply(401, {"error": "sign in"}, origin)
            cur = db.execute("INSERT INTO notes(owner,text) VALUES(?,?)", (me["id"], body.get("text", "")))
            db.commit()
            return self.reply(200, {"id": cur.lastrowid, "text": body.get("text", "")}, origin)
        self.reply(404, {"error": "no"}, origin)

    def do_GET(self):
        origin = self.headers.get("Origin")
        if self.path == "/": return self.reply(200, {"ok": True}, origin)
        if self.path == "/notes":  # only your own, the way it should be
            me = user_for(self.token())
            if not me: return self.reply(401, {"error": "sign in"}, origin)
            rows = db.execute("SELECT id,text FROM notes WHERE owner=?", (me["id"],)).fetchall()
            return self.reply(200, {"notes": [{"id": r[0], "text": r[1]} for r in rows]}, origin)
        if self.path.startswith("/notes/"):
            me = user_for(self.token())
            if not me: return self.reply(401, {"error": "sign in"}, origin)
            row = db.execute("SELECT id,owner,text FROM notes WHERE id=? AND owner=?", (self.path[7:], me["id"])).fetchone()
            if not row: return self.reply(404, {"error": "gone"}, origin)
            return self.reply(200, {"id": row[0], "owner": row[1], "text": row[2]}, origin)
        if self.path == "/admin/users":
            me = user_for(self.token())
            if not me or me["role"] != "admin": return self.reply(404, {"error": "no"}, origin)  # others can't tell it exists
            rows = db.execute("SELECT id,username,role FROM users").fetchall()
            return self.reply(200, {"users": [{"id": r[0], "username": r[1], "role": r[2]} for r in rows]}, origin)
        self.reply(404, {"error": "no"}, origin)

    def do_DELETE(self):
        origin = self.headers.get("Origin")
        if self.path.startswith("/notes/"):
            me = user_for(self.token())
            if not me: return self.reply(401, {"error": "sign in"}, origin)
            gone = db.execute("DELETE FROM notes WHERE id=? AND owner=?", (self.path[7:], me["id"])).rowcount
            db.commit()
            return self.reply(200, {"deleted": True}, origin) if gone else self.reply(404, {"error": "gone"}, origin)
        self.reply(404, {"error": "no"}, origin)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
