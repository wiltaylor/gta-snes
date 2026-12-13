"""Serve only the ready-to-share web folder. Bind to loopback by default."""

import argparse
import http.server
import threading
import webbrowser
from functools import partial
from pathlib import Path
from typing import ClassVar

WEB = Path(__file__).resolve().parents[1] / "web"


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map: ClassVar[dict] = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".wasm": "application/wasm",
        ".sfc": "application/octet-stream",
        ".js": "text/javascript",
        ".woff2": "font/woff2",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8160)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    handler = partial(Handler, directory=str(WEB))
    try:
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    except OSError:
        if not args.open:
            raise
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    url = f"http://127.0.0.1:{httpd.server_port}/"
    print(f"Hotwire Bay · {url}  (Ctrl+C to quit)", flush=True)
    if args.open:
        opener = threading.Timer(0.2, webbrowser.open, args=[url])
        opener.daemon = True
        opener.start()
    with httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
