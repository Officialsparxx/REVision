"""Serve one application document to a loopback browser without listing any files."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import monotonic


class Preview(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") != "127.0.0.1:%d" % self.server.server_port or self.path != "/app":
            self.send_error(404)
            return
        data = self.server.path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("page", type=Path)
    parser.add_argument("--seconds", type=int, default=480)
    opts = parser.parse_args()
    if opts.page.suffix.lower() != ".html" or not opts.page.is_file():
        parser.error("select a built HTML app")
    with ThreadingHTTPServer(("127.0.0.1", 0), Preview) as s:
        s.path = opts.page
        print("http://127.0.0.1:%d/app" % s.server_port, flush=True)
        s.timeout = 1.0
        until = monotonic() + opts.seconds
        while monotonic() < until:
            s.handle_request()
