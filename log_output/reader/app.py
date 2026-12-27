import os
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", 3000))
LOG_FILE = os.environ.get("LOG_FILE", "/shared/log.txt")
PING_PONG_URL = os.environ.get("PING_PONG_URL", "http://ping-pong-svc:1234/pings")
INFO_FILE = os.environ.get("INFO_FILE", "/config/information.txt")
MESSAGE = os.environ.get("MESSAGE", "not found")


def last_line(path):
    try:
        with open(path) as f:
            lines = [line.strip() for line in f if line.strip()]
        return lines[-1] if lines else None
    except FileNotFoundError:
        return None

def read_info():
    try:
        with open(INFO_FILE) as f:
            return f.read().strip()
    except FileNotFoundError:
        return "(file not found)"

def get_pongs():
    try:
        with urllib.request.urlopen(PING_PONG_URL, timeout=3) as resp:
            return resp.read().decode().strip()
    except Exception as e:
        print(f"Could not reach ping-pong: {e}", flush=True)
        return "unavailable"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_response(404)
            self.end_headers()
            return
        line = last_line(LOG_FILE)
        if line is None:
            status, body = 503, b"No log line yet, try again in a few seconds\n"
        else:
            status = 200
            body = (
                f"file content: {read_info()}\n"
                f"env variable: MESSAGE={MESSAGE}\n"
                f"{line}.\n"
                f"Ping / Pongs: {get_pongs()}\n"
            ).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print(f"Server started in port {PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()