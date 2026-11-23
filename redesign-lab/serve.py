"""Local server for the redesign lab: web_build at "/" (same paths as production) and the lab at "/redesign-lab/".

    python redesign-lab/serve.py            # http://127.0.0.1:8770/redesign-lab/
    python redesign-lab/serve.py --port 9000 --open
"""

from __future__ import annotations

import argparse
import http.server
import threading
import webbrowser
from pathlib import Path

LAB = Path(__file__).resolve().parent
SITE = LAB.parent / "web_build"
LAB_PREFIX = "/redesign-lab/"


class LabHandler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path: str) -> str:
        clean = path.split("?", 1)[0].split("#", 1)[0]
        if clean.startswith(LAB_PREFIX) or clean == LAB_PREFIX.rstrip("/"):
            base, rest = LAB, clean[len(LAB_PREFIX) :]
        else:
            base, rest = SITE, clean.lstrip("/")
        target = (base / rest).resolve()
        if not target.is_relative_to(base):
            return str(base / "__outside__")
        return str(target)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format: str, *args: object) -> None:
        pass


def start(port: int) -> http.server.ThreadingHTTPServer:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), LabHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8770)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), LabHandler)
    url = f"http://127.0.0.1:{args.port}{LAB_PREFIX}"
    print(f"Redesign lab: {url}  (Ctrl+C to stop)")
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
