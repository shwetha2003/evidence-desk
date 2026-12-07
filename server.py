"""Serve the demo and JSON API on the loopback interface."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from answers import answer
from retrieval import Index, load_passages

ROOT = Path(__file__).resolve().parent
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


def make_handler(index, model=None):
    class Handler(BaseHTTPRequestHandler):
        def send_content(self, status, media_type, content):
            self.send_response(status)
            self.send_header("Content-Type", media_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(content)

        def send_json(self, status, obj):
            self.send_content(status, "application/json", json.dumps(obj).encode("utf-8"))

        def do_GET(self):
            if self.path == "/api/health":
                self.send_json(200, {"status": "ok", "passages": len(index.passages), "model": model})
                return
            asset = ASSETS.get(self.path)
            if asset:
                name, media_type = asset
                self.send_content(200, media_type, (ROOT / "web" / name).read_bytes())
            else:
                self.send_json(404, {"error": "Route not found."})

        def do_POST(self):
            if self.path != "/api/ask":
                self.send_json(404, {"error": "Route not found."})
                return
            if self.headers.get_content_type() != "application/json":
                self.send_json(415, {"error": "Use application/json."})
                return
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 1 <= size <= 8192:
                    raise ValueError
                body = json.loads(self.rfile.read(size))
                question = body.get("question")
                strategy = body.get("strategy", "hybrid")
                if (not isinstance(question, str) or not 1 <= len(question.strip()) <= 500
                        or strategy not in ("hybrid", "bm25")):
                    raise ValueError
            except (ValueError, AttributeError):
                self.send_json(400, {"error": "Enter a question of 1–500 characters and select a valid retriever."})
                return
            self.send_json(200, answer(index, question.strip(), strategy, model))

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--corpus", type=Path, default=ROOT / "corpus")
    parser.add_argument("--model", help="Local Ollama model name")
    args = parser.parse_args()
    index = Index(load_passages(args.corpus))
    if not index.passages:
        parser.error(f"No Markdown passages found in {args.corpus}")
    with ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(index, args.model)) as server:
        print(f"Evidence Desk is running at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
