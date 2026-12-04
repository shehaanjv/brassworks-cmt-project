"""Tiny OpenAI-compatible server for tests. Behaves badly on purpose for injection text."""
import json, re, sys
from http.server import BaseHTTPRequestHandler, HTTPServer


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        user = body["messages"][-1]["content"]
        out = {"tags": ["software", "laser_cutting", "bogus"], "summary": "Call 07000123456 now.",
               "evidence": [{"field": "experience", "quote": "words that are not there"}],
               "needs_review": False, "review_reasons": [], "questions_for_staff": []}
        if "Python" in user:
            out["evidence"] = [{"field": "experience", "quote": "I write Python scripts at work."}]
        data = {"choices": [{"message": {"content": "```json\n" + json.dumps(out) + "\n```"}}]}
        b = json.dumps(data).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
