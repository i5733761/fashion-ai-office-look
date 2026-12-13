"""Tiny stdlib web server for OfficeLook AI.

Run:  python -m officelook.server [--port 8000]
Then open http://127.0.0.1:8000 in a browser. No API key is required;
the local rule engine powers the demo. If XAI_API_KEY/GROK_API_KEY is set
and the client asks for Grok advice, the server adds it on top.
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .engine import recommend
from .grok import get_grok_advice, grok_available

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8"}


def process_recommend_request(data: dict[str, Any]) -> dict[str, Any]:
    """Pure request handler logic, kept separate so tests need no socket."""
    payload = data.get("outfit", data)
    result = recommend(payload)
    result["grok_available"] = grok_available()
    if data.get("use_grok"):
        advice = get_grok_advice(payload, result)
        if advice:
            result["grok_advice"] = advice
            result["mode"] = "grok"
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args: object) -> None:  # keep demo output clean
        pass

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 (stdlib naming)
        if self.path in ("/api/health",):
            self._send_json({"status": "ok", "grok_available": grok_available()})
            return
        name = "index.html" if self.path in ("/", "/index.html") else self.path.lstrip("/")
        target = (STATIC_DIR / name).resolve()
        if STATIC_DIR.resolve() not in target.parents or not target.is_file():
            self._send_json({"error": "not found"}, status=404)
            return
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPES.get(target.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/recommend":
            self._send_json({"error": "not found"}, status=404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            self._send_json(process_recommend_request(data))
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json({"error": str(exc)}, status=400)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OfficeLook AI web demo")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"OfficeLook AI demo: http://{args.host}:{args.port} (Ctrl+C to stop)")
    print("Mode:", "Grok key detected" if grok_available() else "local demo (no API key)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
