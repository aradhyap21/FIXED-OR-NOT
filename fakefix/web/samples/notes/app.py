"""A small notes API, the kind a weekend project or an AI might produce.

It works, and it has the holes those apps usually have. Fixed or Not uses it to show
what the checker finds. Do not copy it: every weakness here is on purpose.
"""
import json, sqlite3, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API_SECRET = "demo-not-a-real-secret-change-me"  # a secret left in the code, on purpose
DB = os.environ.get("NOTES_DB", "notes.db")
db = sqlite3.connect(DB, check_same_thread=False)
db.executescript("""
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, role TEXT);
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, owner INTEGER, text TEXT);
""")


def user_for(token):
    if not token or not token.startswith("tok-"): return None  # tok-1, tok-2: anyone can count
    row = db.execute("SELECT id, username, role FROM users WHERE id=?", (token[4:],)).fetchone()
    return row and {"id": row[0], "username": row[1], "role": row[2]}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def reply(self, code, body, origin=None):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        if origin:  # reflects whatever site asked, and lets it read the answer with the cookie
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
            role = body.get("role", "user")  # takes the role straight from the request
            try:
                cur = db.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)",
                                 (body.get("username"), body.get("password"), role))
                db.commit()
            except sqlite3.IntegrityError: return self.reply(409, {"error": "taken"}, origin)
            return self.reply(200, {"token": f"tok-{cur.lastrowid}", "id": cur.lastrowid, "role": role}, origin)
        if self.path == "/login":
            q = ("SELECT id FROM users WHERE username='%s' AND password='%s'"  # builds SQL by hand
                 % (body.get("username", ""), body.get("password", "")))
            try: row = db.execute(q).fetchone()
            except sqlite3.Error as e: return self.reply(500, {"error": str(e)}, origin)
            if not row: return self.reply(401, {"error": "bad login"}, origin)
            return self.reply(200, {"token": f"tok-{row[0]}"}, origin)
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
        if self.path.startswith("/notes/"):  # any note, no owner check, no sign-in needed
            row = db.execute("SELECT id,owner,text FROM notes WHERE id=?", (self.path[7:],)).fetchone()
            if not row: return self.reply(404, {"error": "gone"}, origin)
            return self.reply(200, {"id": row[0], "owner": row[1], "text": row[2]}, origin)
        if self.path == "/admin/users":  # no admin check, and it hands back the passwords
            rows = db.execute("SELECT id,username,password,role FROM users").fetchall()
            return self.reply(200, {"users": [{"id": r[0], "username": r[1], "password": r[2], "role": r[3]} for r in rows]}, origin)
        self.reply(404, {"error": "no"}, origin)

    def do_DELETE(self):
        origin = self.headers.get("Origin")
        if self.path.startswith("/notes/"):  # deletes any note, no owner check
            db.execute("DELETE FROM notes WHERE id=?", (self.path[7:],))
            db.commit()
            return self.reply(200, {"deleted": True}, origin)
        self.reply(404, {"error": "no"}, origin)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
