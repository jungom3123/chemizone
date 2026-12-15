"""Shared helpers for the quality audits: a quiet local server for web_build and the page list."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web_build'
REPORTS = ROOT / 'production_artifacts/quality'


class Quiet(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, '.md': 'text/markdown; charset=utf-8',
                      '.txt': 'text/plain; charset=utf-8', '.woff2': 'font/woff2', '.webp': 'image/webp'}

    def log_message(self, *_args):
        pass

    def do_GET(self):
        try:
            super().do_GET()
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass


@contextmanager
def serve(web=WEB):
    server = ThreadingHTTPServer(('127.0.0.1', int(os.environ.get('QUALITY_PORT', 0))), partial(Quiet, directory=str(web)))
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}'
    finally:
        server.shutdown()
        server.server_close()
        worker.join()


def pages(web=WEB):
    """Every public HTML page, 404 included, in a stable order."""
    return sorted(path.relative_to(web).as_posix() for path in web.rglob('*.html'))


def write_report(name, data):
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / f'{name}.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
