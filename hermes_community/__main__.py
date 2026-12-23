"""Run the local Community Edition without opening any external services by default."""
import argparse
import http.client
import json
import re
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .state import Demo, answer, fields, string

LOOPBACK = "127.0.0.1"
BODY_LIMIT = 8192
ASSETS = Path(__file__).parent / "web"
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
    "/barcode.js": ("barcode.js", "application/javascript; charset=utf-8"),
}
ACTIONS = {
    "calendar/propose", "calendar/decide", "memory/add", "memory/delete",
    "health/consent", "health/import", "reset", "assistant",
}


class LocalModel:
    def __init__(self, name):
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,99}", name) or "cloud" in name.lower():
            raise ValueError("Choose an installed local Ollama model")
        self.name = name

    def reply(self, prompt):
        payload = {"model": self.name, "stream": False, "messages": [{"role": "user", "content": prompt}]}
        connection = http.client.HTTPConnection(LOOPBACK, 11434, timeout=12)
        try:
            connection.request("POST", "/api/chat", json.dumps(payload), {"Content-Type": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError("Local model unavailable")
            data = response.read(65_537)
            if len(data) > 65_536:
                raise ValueError("Local model response exceeded limit")
            result = json.loads(data)
            text = result["message"]["content"]
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Invalid model response")
            return text[:8000]
        except (OSError, http.client.HTTPException, TypeError, KeyError, ValueError) as error:
            raise ValueError("Local model unavailable or returned an invalid reply") from error
        finally:
            connection.close()


def handler(demo, access, origin, model=None):
    host = origin.removeprefix("http://")

    class LocalHandler(BaseHTTPRequestHandler):
        server_version = "HermesCOS-Community"
        sys_version = ""

        def setup(self):
            self.request.settimeout(5)
            super().setup()

        def log_message(self, *_args):
            pass

        def reply(self, status, value, media="application/json; charset=utf-8"):
            data = json.dumps(value, ensure_ascii=True).encode() if not isinstance(value, bytes) else value
            self.send_response(status)
            for header, content in {
                "Content-Type": media,
                "Content-Length": str(len(data)),
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": (
                    "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                    "img-src 'self' blob:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
                ),
            }.items():
                self.send_header(header, content)
            self.end_headers()
            self.wfile.write(data)

        def allowed_host(self):
            return self.headers.get_all("Host") == [host]

        def authorized(self):
            bearer = self.headers.get_all("Authorization", [])
            return len(bearer) == 1 and secrets.compare_digest(bearer[0].encode(), ("Bearer " + access).encode())

        def do_GET(self):
            if not self.allowed_host():
                return self.reply(403, {"error": "Invalid host"})
            if self.path in STATIC:
                file, media = STATIC[self.path]
                return self.reply(200, (ASSETS / file).read_bytes(), media)
            if self.path == "/api/state" and self.authorized():
                return self.reply(200, {**demo.view(), "local_model": model is not None})
            return self.reply(404, {"error": "Unavailable"})

        def do_POST(self):
            if not self.allowed_host() or self.headers.get_all("Origin") != [origin] or not self.authorized():
                return self.reply(403, {"error": "Unlock the local Dashboard"})
            action = self.path.removeprefix("/api/")
            if self.path != "/api/" + action or action not in ACTIONS:
                return self.reply(404, {"error": "Unavailable"})
            lengths = self.headers.get_all("Content-Length", [])
            if (len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,4}", lengths[0])
                    or not 0 < int(lengths[0]) <= BODY_LIMIT or self.headers.get("Transfer-Encoding")
                    or self.headers.get_content_type() != "application/json"):
                return self.reply(400, {"error": "Invalid request"})
            try:
                body = json.loads(self.rfile.read(int(lengths[0])))
                if action == "assistant":
                    fields(body, "prompt", "local")
                    prompt = string(body["prompt"], 2000)
                    if type(body["local"]) is not bool or (body["local"] and model is None):
                        raise ValueError("Selected model is unavailable")
                    result = {"answer": model.reply(prompt) if body["local"] else answer(demo, prompt)}
                else:
                    result = demo.run(action, body)
            except (ValueError, TypeError, RecursionError) as error:
                message = str(error) if type(error) is ValueError and not str(error).startswith("Invalid isoformat") else "Invalid request"
                return self.reply(400, {"error": message})
            return self.reply(200, result)

    return LocalHandler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--ollama-model", help="Opt into an installed local Ollama model")
    options = parser.parse_args()
    if not 1024 <= options.port <= 65535:
        parser.error("Choose a port from 1024 through 65535")
    try:
        model = LocalModel(options.ollama_model) if options.ollama_model else None
    except ValueError as error:
        parser.error(str(error))
    access = secrets.token_urlsafe(24)
    origin = f"http://{LOOPBACK}:{options.port}"
    with HTTPServer((LOOPBACK, options.port), handler(Demo(), access, origin, model)) as server:
        print(f"{origin}\nDashboard unlock code: {access}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
