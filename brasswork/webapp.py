"""Review app: python -m brasswork.webapp --output output [--port 8000]
Standard library only. Decisions live in SQLite, append-only (full history)."""
import argparse, csv, io, json, os, sqlite3, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

DECISIONS = {"book_induction", "ask_more_info", "decline"}
HERE = os.path.dirname(__file__)


def read_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()] if os.path.exists(p) else []


class Store:
    def __init__(self, out, db):
        self.out, self.db = out, db
        os.makedirs(os.path.dirname(db) or ".", exist_ok=True)
        with self.conn() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS decision_log(id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id TEXT NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '',
                staff TEXT NOT NULL, decided_at TEXT NOT NULL)""")

    def conn(self):
        return sqlite3.connect(self.db)

    def load(self):
        o = self.out
        apps = {a["application_id"]: a for a in read_jsonl(os.path.join(o, "applications_current.jsonl"))}
        drafts = {d["application_id"]: d for d in read_jsonl(os.path.join(o, "drafts.jsonl"))}
        checks = {}
        p = os.path.join(o, "rule_checks.csv")
        if os.path.exists(p):
            for r in csv.DictReader(open(p, encoding="utf-8")):
                checks.setdefault(r["application_id"], []).append(r)
        return apps, drafts, checks

    def current(self):
        with self.conn() as c:
            rows = c.execute("SELECT application_id, decision, reason, staff, decided_at, id FROM decision_log "
                             "WHERE id IN (SELECT MAX(id) FROM decision_log GROUP BY application_id)").fetchall()
        return {r[0]: dict(zip(("application_id", "decision", "reason", "staff", "decided_at", "id"), r)) for r in rows}

    def history(self, aid=None):
        q = "SELECT id, application_id, decision, reason, staff, decided_at FROM decision_log"
        args = ()
        if aid:
            q, args = q + " WHERE application_id=?", (aid,)
        with self.conn() as c:
            rows = c.execute(q + " ORDER BY id", args).fetchall()
        return [dict(zip(("id", "application_id", "decision", "reason", "staff", "decided_at"), r)) for r in rows]

    def record(self, aid, decision, reason, staff):
        with self.conn() as c:
            c.execute("INSERT INTO decision_log(application_id,decision,reason,staff,decided_at) VALUES(?,?,?,?,?)",
                      (aid, decision, reason, staff, time.strftime("%Y-%m-%dT%H:%M:%S%z")))


def csv_safe(v):
    """Stop spreadsheet formula injection from free-text reasons."""
    v = str(v)
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def decisions_csv(store, history=False):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["application_id", "decision", "reason", "staff", "decided_at"] + (["is_current"] if history else []))
    cur = store.current()
    rows = store.history() if history else cur.values()
    for r in rows:
        extra = [int(cur.get(r["application_id"], {}).get("id") == r["id"])] if history else []
        w.writerow([r["application_id"], r["decision"], csv_safe(r["reason"]), csv_safe(r["staff"]), r["decided_at"]] + extra)
    return buf.getvalue()


def make_handler(store):
    class H(BaseHTTPRequestHandler):
        def send(self, code, body, ctype="application/json", extra=None):
            b = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(b)

        def js(self, obj, code=200):
            self.send(code, json.dumps(obj, ensure_ascii=False))

        def do_GET(self):
            path = unquote(urlparse(self.path).path)
            if path == "/":
                return self.send(200, open(os.path.join(HERE, "static", "index.html"), encoding="utf-8").read(), "text/html")
            if path == "/app.js":
                return self.send(200, open(os.path.join(HERE, "static", "app.js"), encoding="utf-8").read(), "text/javascript")
            apps, drafts, checks = store.load()
            cur = store.current()
            if path == "/api/applications":
                out = []
                for aid, a in apps.items():
                    d, ch = drafts.get(aid, {}), checks.get(aid, [])
                    out.append({"application_id": aid, "name": a["applicant"]["name"], "submitted_at": a["submitted_at"],
                                "areas": a["requested_areas"], "tags": d.get("tags", []),
                                "needs_review": d.get("needs_review", True), "drafted_by": d.get("drafted_by", ""),
                                "rule_fails": sum(r["result"] == "fail" for r in ch),
                                "rule_unclear": sum(r["result"] == "unclear" for r in ch),
                                "decision": cur.get(aid, {}).get("decision", "")})
                return self.js(out)
            if path.startswith("/api/applications/"):
                aid = path.rsplit("/", 1)[1]
                if aid not in apps:
                    return self.js({"error": "not found"}, 404)
                return self.js({"application": apps[aid], "draft": drafts.get(aid), "checks": checks.get(aid, []),
                                "current": cur.get(aid), "history": store.history(aid)})
            if path in ("/decisions.csv", "/decisions_history.csv"):
                data = decisions_csv(store, history=path == "/decisions_history.csv")
                if path == "/decisions.csv":  # also keep a copy next to the other outputs
                    open(os.path.join(store.out, "decisions.csv"), "w", newline="", encoding="utf-8").write(data)
                return self.send(200, data, "text/csv", {"Content-Disposition": f"attachment; filename={path[1:]}"})
            self.js({"error": "not found"}, 404)

        def do_POST(self):
            path = urlparse(self.path).path
            parts = path.strip("/").split("/")
            if len(parts) != 4 or parts[:2] != ["api", "applications"] or parts[3] != "decision":
                return self.js({"error": "not found"}, 404)
            apps, _, _ = store.load()
            if parts[2] not in apps:
                return self.js({"error": "unknown application"}, 404)
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            except Exception:
                return self.js({"error": "bad JSON"}, 400)
            decision, reason, staff = body.get("decision"), str(body.get("reason") or "").strip(), str(body.get("staff") or "").strip()
            if decision not in DECISIONS:
                return self.js({"error": "decision must be one of " + ", ".join(sorted(DECISIONS))}, 400)
            if not staff:
                return self.js({"error": "reviewer name is required"}, 400)
            if decision == "decline" and not reason:
                return self.js({"error": "a reason is required to decline"}, 400)
            store.record(parts[2], decision, reason[:1000], staff[:80])
            self.js({"ok": True, "current": store.current()[parts[2]], "history": store.history(parts[2])})

        def log_message(self, *a):
            pass
    return H


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default="output")
    ap.add_argument("--db", default="review_data/decisions.db")
    ap.add_argument("--port", type=int, default=8000)
    a = ap.parse_args(argv)
    if not os.path.exists(os.path.join(a.output, "applications_current.jsonl")):
        raise SystemExit("Run the pipeline first (it writes applications_current.jsonl and drafts.jsonl to the output folder).")
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(Store(a.output, a.db)))
    print(f"Review app on http://127.0.0.1:{a.port}  (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
