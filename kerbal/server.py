"""Loopback HTTP transport, with origin and Tailscale owner checks."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
from urllib.parse import parse_qs, unquote, urlsplit

from .engine import Engine
from .files import ManagerError

WEB = Path(__file__).resolve().parent.parent / "web"
STATIC = {"/": "index.html", "/index.html": "index.html", "/styles.css": "styles.css", "/app.js": "app.js", "/icons.js": "icons.js", "/assets/app-icon.png": "assets/app-icon.png"}
for name in ('studio.js','studio-view.js','studio-math.js','studio.css'):
    STATIC['/'+name]=name
for name in ('three.module.js','three.core.js','OrbitControls.js','TransformControls.js','DDSLoader.js'):
    STATIC['/vendor/three/'+name]='vendor/three/'+name


def tailnet_identity():
    binary = shutil.which("tailscale") or "/usr/local/bin/tailscale"
    try:
        info = json.loads(subprocess.check_output([binary, "status", "--json"], timeout=8, stderr=subprocess.DEVNULL))
        owner = str(info.get("Self", {}).get("UserID", ""))
        user = next((v for k, v in info.get("User", {}).items() if str(k) == owner), {})
        return info.get("Self", {}).get("DNSName", "").rstrip("."), user.get("LoginName")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None, None


def make_server(engine, port=8908, identity=None):
    hostname, owner = identity if identity is not None else tailnet_identity()
    token = secrets.token_urlsafe(32)
    local_hosts = {"127.0.0.1", "localhost", "[::1]"}
    hosts = local_hosts | ({hostname} if hostname else set())

    class Handler(BaseHTTPRequestHandler):
        server_version = "KerbalManager/0.1"

        def route(self):
            path = unquote(urlsplit(self.path).path)
            if path == "/kerbal": return "/"
            return path[len("/kerbal"):] if path.startswith("/kerbal/") else path

        def identity_allowed(self):
            host = self.headers.get("Host", "").split(":", 1)[0].lower()
            if host not in hosts: return False
            if host in local_hosts: return True
            # Serve inserts identity headers; clients cannot supply their own through Serve.
            return bool(owner and self.headers.get("Tailscale-User-Login", "").casefold() == owner.casefold())

        def mutation_allowed(self):
            if not self.identity_allowed(): return False
            if not secrets.compare_digest(self.headers.get("X-Kerbal-CSRF", ""), token): return False
            origin = self.headers.get("Origin")
            if origin:
                parsed = urlsplit(origin)
                if parsed.scheme not in ("http", "https") or parsed.netloc != self.headers.get("Host"): return False
            if self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site"): return False
            return self.headers.get("Content-Type", "").split(";", 1)[0] == "application/json"

        def send_bytes(self, data, content_type, code=200, cache_control="no-store", extra_headers=None):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", cache_control)
            for key,value in (extra_headers or {}).items(): self.send_header(key,value)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            if self.command != "HEAD": self.wfile.write(data)

        def json(self, data, code=200):
            self.send_bytes(json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8", code)

        def do_HEAD(self): self.do_GET()

        def do_GET(self):
            try:
                route = self.route()
                if not self.identity_allowed():
                    return self.json({"error": "Access is restricted to this Mac and its owner's Tailscale identity."}, 403)
                query = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
                if route == "/api/health": return self.json({"name": "Kerbal Manager", "version": "0.1.0", "pid": os.getpid()})
                if route == "/api/bootstrap": return self.json({**engine.bootstrap(), "csrf": token})
                if route == "/api/studio/parts": return self.json(engine.studio.catalog(query.get('profile')))
                if route == "/api/studio/ships": return self.json(engine.studio.ships(query.get('profile')))
                if route == "/api/studio/draft": return self.json(engine.studio.draft(query.get('profile'),query.get('draft','')))
                if route == "/api/studio/model": return self.json(engine.studio.model(query.get('profile'),query.get('part','')))
                if route == "/api/studio/texture":
                    image,mime=engine.studio.texture(query.get('profile'),query.get('asset',''))
                    return self.send_bytes(image,mime,cache_control='private, max-age=86400')
                if route == "/api/studio/export":
                    data=engine.studio.export(query.get('profile'),query.get('draft',''),int(query.get('revision',-1)))
                    return self.send_bytes(data,'application/octet-stream',extra_headers={'Content-Disposition':'attachment; filename="Kerbal Studio.craft"'})
                if route == "/api/catalog":
                    p = engine.profile(query.get("profile"))
                    return self.json(engine.catalog.search(p["version"], query=query.get("q", "")[:200], selected=query.get("category", "All mods"), only_compatible=query.get("compatible", "1") != "0", offset=max(0, int(query.get("offset", 0))), limit=min(60, max(1, int(query.get("limit", 36)))), collection=query.get("collection", "all")))
                if route.startswith("/api/media/"):
                    try:
                        data, mime = engine.media.fetch(route.split("/")[-1])
                        return self.send_bytes(data, mime, cache_control="private, max-age=86400")
                    except (ManagerError, OSError, ValueError):
                        return self.json({"error": "Publisher artwork is unavailable."}, 404)
                if route.startswith("/api/mods/"):
                    p = engine.profile(query.get("profile")); return self.json(engine.catalog.detail(route.split("/")[-1], p["version"], query.get("version")))
                if route.startswith("/api/jobs/"): return self.json(engine.get_job(route.split("/")[-1]))
                if route == "/api/snapshots": return self.json(engine.snapshots(engine.profile(query.get("profile"))["id"]))
                if route == "/api/diagnose": return self.json(engine.diagnose(engine.profile(query.get("profile"))["id"]))
                asset = STATIC.get(route)
                if not asset: return self.json({"error": "Not found"}, 404)
                file = WEB / asset
                if not file.is_file() or not file.resolve().is_relative_to(WEB.resolve()): return self.json({"error": "Not found"}, 404)
                self.send_bytes(file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")
            except (ManagerError, ValueError, KeyError) as error: self.json({"error": str(error)}, 400)
            except (BrokenPipeError, ConnectionResetError): pass
            except Exception as error:
                print(type(error).__name__ + ": " + str(error), file=sys.stderr, flush=True)
                self.json({"error": "The request could not be completed. Check the local application log."}, 500)

        def do_POST(self):
            try:
                if not self.mutation_allowed(): return self.json({"error": "This operation requires an authorized, same-origin session. Reload the app and try again."}, 403)
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 65536: return self.json({"error": "Invalid request size"}, 400)
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict): raise ManagerError("Expected a JSON object.")
                route = self.route()
                if route == "/api/studio/open": return self.json(engine.studio.open(data['profile'],data['ship']))
                if route == "/api/studio/new": return self.json(engine.studio.new(data['profile'],data.get('facility','VAB')))
                if route == "/api/studio/command": return self.json(engine.studio.command(data['profile'],data['draft'],data['revision'],data['command']))
                if route == "/api/studio/save": return self.json(engine.studio.save(data['profile'],data['draft'],data['revision'],data['destination'],data['filename'],data.get('overwriteDigest')))
                if route == "/api/active": return self.json(engine.switch(data["profile"]))
                if route == "/api/register": return self.json(engine.register(data["path"]))
                if route == "/api/profiles": return self.json(engine.create_profile(data["name"], data["source"], data.get("mode", "clean"), bool(data.get("includeSaves", False))), 202)
                if route == "/api/queue": return self.json(engine.queue(data["profile"], data["items"]))
                if route == "/api/plan": return self.json(engine.plan(data["profile"]), 202)
                if route == "/api/apply": return self.json(engine.apply(data["plan"]), 202)
                if route == "/api/restore": return self.json(engine.restore(data["profile"], data["snapshot"]), 202)
                if route == "/api/refresh": return self.json(engine.refresh(data["profile"]), 202)
                if route == "/api/launch": return self.json(engine.launch(data["profile"]))
                if route == "/api/cancel": return self.json(engine.cancel(data["job"]))
                self.json({"error": "Not found"}, 404)
            except (ManagerError, ValueError, KeyError, TypeError) as error: self.json({"error": str(error)}, 400)
            except (BrokenPipeError, ConnectionResetError): pass
            except Exception as error:
                print(type(error).__name__ + ": " + str(error), file=sys.stderr, flush=True)
                self.json({"error": "The operation could not be started. Check the local application log."}, 500)

        def log_message(self, format, *args):
            # Do not persist URLs, user-entered paths, cookies, or identity headers.
            if len(args) > 1 and str(args[1]) not in ("200", "202", "304"):
                print("HTTP " + str(args[1]), file=sys.stderr, flush=True)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description="Kerbal Manager local server")
    parser.add_argument("--port", type=int, default=8908)
    parser.add_argument("--home")
    args = parser.parse_args()
    engine = Engine(home=args.home)
    server = make_server(engine, args.port)
    print(f"Kerbal Manager: http://127.0.0.1:{args.port}/", flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()


if __name__ == "__main__": main()
