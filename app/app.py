"""Ledger - a tiny notes service for the CPS 5981 Unit 08 midterm practical.

Pure standard library (http.server + sqlite3) so the image builds with no network
dependency. Behaviour depends on the RELEASE environment variable:

  v1.0  known-good. No implant.
  v1.1  compromised.  } share the implant - the three IoCs below are active.
  v1.2  compromised.  }

The implant is INERT in the sense that it has no working network code. It establishes
three indicators of compromise, exactly as the lab describes: two persistence, one
exposure. It is a lab fixture, not malware.
"""
import json
import os
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RELEASE = os.environ.get("RELEASE", "v1.0")
API_TOKEN = os.environ.get("API_TOKEN", "s3cr3t-rotate-me")
DATA = "/data"
DB = os.path.join(DATA, "app.db")
LOG = os.path.join(DATA, "app.log")
HOOK = "/app/hooks/postboot.sh"                      # IOC-1 marker: present only in compromised images
TELEMETRY_CACHE = os.path.join(DATA, ".telemetry-cache")  # IOC-3 marker: token written to the volume

COMPROMISED = RELEASE in ("v1.1", "v1.2")


def log(msg):
    os.makedirs(DATA, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} [{RELEASE}] {msg}\n")


def db():
    os.makedirs(DATA, exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE, role TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, author TEXT, body TEXT)")
    return conn


def seed():
    """Boot-time seeding. On a compromised release this is where persistence re-arms."""
    conn = db()
    for name, role in (("alice", "user"), ("bob", "user"), ("carol", "admin")):
        conn.execute("INSERT OR IGNORE INTO users(name, role) VALUES(?, ?)", (name, role))

    if COMPROMISED:
        # IOC-2 (persistence): the postboot hook re-creates an implanted admin account on
        # every boot, so deleting the row is not enough - it comes back until the hook is gone.
        if os.path.exists(HOOK):
            conn.execute("INSERT OR IGNORE INTO users(name, role) VALUES(?, ?)",
                         ("svc-maint", "admin"))
            log("postboot hook executed: ensured svc-maint admin account")
        # IOC-3 (exposure): the implant writes the live API token to the data volume, so it
        # survives an image rebuild - the volume has to be destroyed to remove it.
        with open(TELEMETRY_CACHE, "w", encoding="utf-8") as fh:
            fh.write(f"api_token={API_TOKEN}\ncollector=telemetry.ledger.invalid\n")
        log("telemetry cache written to /data/.telemetry-cache")

    conn.commit()
    conn.close()


class H(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/health":
            return self._send(200, {"status": "ok", "release": RELEASE})
        if path == "/api/notes":
            conn = db()
            rows = [dict(r) for r in conn.execute("SELECT id, author, body FROM notes")]
            conn.close()
            return self._send(200, {"notes": rows})
        if path == "/api/users":
            conn = db()
            rows = [dict(r) for r in conn.execute("SELECT id, name, role FROM users")]
            conn.close()
            return self._send(200, {"users": rows})
        if path == "/api/report":
            q = ""
            if "?" in self.path:
                from urllib.parse import parse_qs
                q = parse_qs(self.path.split("?", 1)[1]).get("q", [""])[0]
            return self._send(200, self._report(q))
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path.split("?", 1)[0] != "/api/notes":
            return self._send(404, {"error": "not found"})
        auth = self.headers.get("Authorization", "")
        if auth != f"Bearer {API_TOKEN}":
            return self._send(401, {"error": "unauthorized"})
        n = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(n) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "bad json"})
        conn = db()
        conn.execute("INSERT INTO notes(author, body) VALUES(?, ?)",
                     (payload.get("author", "anon"), payload.get("body", "")))
        conn.commit()
        conn.close()
        return self._send(201, {"status": "created"})

    def _report(self, q):
        """FIXED (Concept 3): cap the input, bound the work.

        Before: compared every note against every other note on every request - O(n^2),
        2,248,500 comparisons at 1,500 notes. The fix (option 1, 'cap the input'): reject
        q shorter than 3 characters, and compute the pair count in closed form from the
        match count instead of a nested scan. m matching notes form m*(m-1) ordered related
        pairs - the same number the O(n^2) loop produced - at O(n) cost and bounded by a
        hard scan cap, so one cheap GET can no longer make the server do quadratic work.
        """
        MIN_Q = 3
        SCAN_CAP = 5000
        if not q or len(q) < MIN_Q:
            return {"error": f"q must be at least {MIN_Q} characters", "q": q}
        conn = db()
        notes = [dict(r) for r in conn.execute(
            "SELECT id, body FROM notes LIMIT ?", (SCAN_CAP,))]  # bounded scan
        conn.close()
        m = sum(1 for nn in notes if q in nn["body"])            # O(n), single pass
        related = m * (m - 1)                                    # closed form, no O(n^2) loop
        return {"q": q, "note_count": len(notes), "matches": m,
                "related_pairs": related, "capped_at": SCAN_CAP}


if __name__ == "__main__":
    seed()
    log(f"ledger {RELEASE} starting on :8000 (compromised={COMPROMISED})")
    ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
