"""Serve only this prototype directory; never list directories or follow symlinks."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
PUBLIC = {"/": "index.html", "/index.html": "index.html", "/styles.css": "styles.css", "/app.js": "app.js", "/icon.svg": "icon.svg", "/assets/lunar-frontier.png": "assets/lunar-frontier.png", "/assets/catalog-atlas.png": "assets/catalog-atlas.png"}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        self._serve(super().do_GET)

    def do_HEAD(self):
        self._serve(super().do_HEAD)

    def _serve(self, method):
        route = urlsplit(self.path).path
        for prefix in ("/kerbal-prototype", "/kerbal"):
            if route.startswith(prefix + "/"):
                route = route[len(prefix):]
                break
        target = PUBLIC.get(route)
        if not target or not (ROOT / target).is_file() or not (ROOT / target).resolve().is_relative_to(ROOT):
            self.send_error(404)
            return
        self.path = "/" + target
        method()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'none'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'")
        super().end_headers()


if __name__ == "__main__":
    print("Kerbal prototype: http://127.0.0.1:8910/", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8910), Handler).serve_forever()
