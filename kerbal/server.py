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
from .assistant import Assistant
from .conversations import Conversations
from .files import ManagerError
from .harness.tools import ToolRegistry

WEB = Path(__file__).resolve().parent.parent / "web"
STATIC = {"/": "index.html", "/index.html": "index.html", "/styles.css": "styles.css", "/app.js": "app.js", "/icons.js": "icons.js", "/markdown.js": "markdown.js", "/workspace.js": "workspace.js", "/controls.js": "controls.js", "/actions.js": "actions.js", "/activity.js": "activity.js", "/icon.svg": "icon.svg", "/assets/app-icon.png": "assets/app-icon.png"}


def tailnet_identity():
    binary = shutil.which("tailscale") or "/usr/local/bin/tailscale"
    try:
        info = json.loads(subprocess.check_output([binary, "status", "--json"], timeout=8, stderr=subprocess.DEVNULL))
        owner = str(info.get("Self", {}).get("UserID", ""))
        user = next((v for k, v in info.get("User", {}).items() if str(k) == owner), {})
        return info.get("Self", {}).get("DNSName", "").rstrip("."), user.get("LoginName")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None, None


def make_server(engine, port=8908, identity=None, assistant=None):
    hostname, owner = identity if identity is not None else tailnet_identity()
    token = secrets.token_urlsafe(32)
    assistant = assistant or (Assistant(engine) if hasattr(engine, "home") else None)
    conversations = Conversations(engine, assistant) if assistant and hasattr(engine, 'store') else None
    local_hosts = {"127.0.0.1", "localhost", "[::1]"}
    hosts = local_hosts | ({hostname} if hostname else set())

    class Handler(BaseHTTPRequestHandler):
        server_version = "KerbalManager/0.1"

        def route(self):
            path = unquote(urlsplit(self.path).path)
            for prefix in ("/kerbal-prototype", "/kerbal-next", "/kerbal"):
                if path == prefix: return "/"
                if path.startswith(prefix + "/"): return path[len(prefix):]
            return path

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

        def send_bytes(self, data, content_type, code=200, cache_control="no-store"):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", cache_control)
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
                if route == "/api/health": return self.json({"name": "Vector", "version": "0.1.0", "pid": os.getpid(), "build": os.environ.get("VECTOR_BUILD", "development")})
                if route == "/api/bootstrap": return self.json({**(engine.bootstrap(query["profile"]) if query.get("profile") else engine.bootstrap()), "csrf": token, "assistant": assistant.status() if assistant else {"configured": False}})
                if route == "/api/game-versions": return self.json(engine.game_versions())
                if route == '/api/assistant/grok' and assistant: return self.json(assistant.grok.status())
                if route == '/api/assistant/configuration' and assistant: return self.json(assistant.status())
                if route == "/api/catalog-filters":
                    p = engine.profile_record(query.get("profile"))
                    return self.json(engine.catalog.filter_options())
                if route == '/api/mod-actions' and conversations:
                    profile = query.get('profile')
                    return self.json({'profile': profile, 'permission': conversations.actions.policy(profile), 'actions': conversations.actions.list(profile)})
                if route == '/api/assistant/thread' and conversations:
                    return self.json(conversations.thread(query.get('profile')))
                if route.startswith('/api/assistant/runs/') and conversations:
                    return self.json(conversations.get(route.split('/')[-1]))
                if route == "/api/catalog":
                    p = engine.profile_record(query.get("profile"))
                    return self.json(engine.catalog.search(p["version"], query=query.get("q", "")[:200], selected=query.get("category", "All mods"), only_compatible=bool(p.get("version")) and query.get("compatible", "1") != "0", offset=max(0, int(query.get("offset", 0))), limit=min(60, max(1, int(query.get("limit", 36)))), collection=query.get("collection", "all"), categories=query.get("categories", "").split("|") if query.get("categories") else ()))
                if route.startswith("/api/media/"):
                    try:
                        data, mime = engine.media.fetch(route.split("/")[-1])
                        return self.send_bytes(data, mime, cache_control="private, max-age=86400")
                    except (ManagerError, OSError, ValueError):
                        return self.json({"error": "Publisher artwork is unavailable."}, 404)
                if route.startswith("/api/mods/"):
                    p = engine.profile_record(query.get("profile")); return self.json(engine.catalog.detail(route.split("/")[-1], p["version"], query.get("version")))
                if route.startswith("/api/plans/"): return self.json(engine.review_plan(route.split("/")[-1]))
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
                maximum = 262144 if self.route() == "/api/assistant" else 65536
                if not 0 < length <= maximum: return self.json({"error": "Invalid request size"}, 400)
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict): raise ManagerError("Expected a JSON object.")
                route = self.route()
                if route == "/api/assistant/configuration":
                    if not assistant: raise ManagerError("Assistant unavailable")
                    return self.json(assistant.save_configuration(data))
                if route in ('/api/assistant/grok/connect', '/api/assistant/grok/cancel', '/api/assistant/grok/disconnect') and assistant:
                    method={'connect':assistant.grok.connect,'cancel':assistant.grok.cancel,'disconnect':assistant.grok.disconnect}[route.split('/')[-1]]
                    return self.json(method(data))
                if route == '/api/assistant/permission' and conversations:
                    if set(data) != {'profile', 'mode'}: raise ManagerError('Send only a profile and permission mode.')
                    return self.json(conversations.actions.set_policy(data['profile'], data['mode']))
                if route == '/api/assistant/decision' and conversations:
                    if set(data) != {'profile', 'action', 'decision'}: raise ManagerError('Send only the profile, action and decision.')
                    return self.json(conversations.actions.decide(data['profile'], data['action'], data['decision']))
                if route == '/api/mod-action' and conversations:
                    if set(data) != {'profile', 'id', 'action', 'version', 'requestId'}: raise ManagerError('Send only a typed mod request and request identifier.')
                    return self.json(conversations.actions.begin_manual(data['profile'], data['id'], data['action'], data['version'], data['requestId']), 202)
                if route == '/api/agent/tool' and conversations:
                    expected={'profile','name','arguments'}|({'requestId'} if data.get('name')=='queue_mod' else set())
                    if set(data)!=expected:raise ManagerError('Send only the profile, registered tool, arguments and required request identifier.')
                    return self.json(ToolRegistry(engine).external(data['name'],data['arguments'],data['profile'],conversations.actions,data.get('requestId')))
                if route == '/api/assistant/runs' and conversations:
                    if set(data) != {'profile', 'text', 'requestId'}:raise ManagerError('Send only a profile, message and request identifier.')
                    return self.json(conversations.start(data['profile'], data['text'], data['requestId']), 202)
                if route == '/api/assistant/cancel' and conversations:
                    if set(data) != {'run'}:raise ManagerError('Send an assistant run identifier.')
                    return self.json(conversations.cancel(data['run']))
                if route == "/api/assistant":
                    if not assistant: raise ManagerError("Assistant unavailable")
                    return self.json(assistant.run(data["profile"], data["messages"]))
                if route == "/api/active": return self.json({**engine.switch(data["profile"]), "assistant": assistant.status() if assistant else {"configured": False}})
                if route == "/api/register": return self.json(engine.register(data["path"]))
                if route == "/api/profile-drafts": return self.json(engine.draft_profile(data["name"]), 201)
                if route == "/api/game-profile": return self.json(engine.prepare_game_profile(data['profile'], data['version'], data.get('name'), data.get('requestId')), 202)
                if route == "/api/steam-auth": return self.json(engine.games.submit_auth(data['job'], data))
                if route == "/api/game-sources": return self.json(engine.add_game_source(data['path']))
                if route == '/api/game-version-delete':
                    if set(data) != {'version', 'requestId'}: raise ManagerError('Send only the cached game version and request identifier.')
                    return self.json(engine.delete_game_version(data['version'], data['requestId']))
                if route == '/api/profile-delete':
                    if set(data) != {'profile', 'requestId'}: raise ManagerError('Send only the archived profile and deletion request identifier.')
                    return self.json(engine.delete_archived_profile(data['profile'], data['requestId']))
                if route == "/api/profile-rename": return self.json(engine.edit_profile(data["profile"], data["name"]))
                if route == "/api/profile-order": return self.json(engine.order_profiles(data["order"]))
                if route == "/api/profile-archive": return self.json(engine.archive_profile(data["profile"]))
                if route == "/api/profile-restore": return self.json(engine.restore_profile(data["profile"]))
                if route == "/api/profiles": return self.json(engine.create_profile(data.get("name", "Profile"), data["source"], data.get("mode", "clean"), bool(data.get("includeSaves", False)), target_id=data.get("target")), 202)
                if route == "/api/queue": return self.json(engine.queue(data["profile"], data["items"], expected=data.get("expected")))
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
    parser = argparse.ArgumentParser(description="Vector local server")
    parser.add_argument("--port", type=int, default=8908)
    parser.add_argument("--home")
    parser.add_argument("--initialize-catalog",action="store_true")
    args = parser.parse_args()
    engine = Engine(home=args.home)
    if args.initialize_catalog:engine.initialize_catalog()
    server = make_server(engine, args.port)
    print(f"Vector: http://127.0.0.1:{args.port}/", flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()


if __name__ == "__main__": main()
