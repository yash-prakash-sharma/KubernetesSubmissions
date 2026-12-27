import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg


def require(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Missing required environment variable: {name}")
    return value


PORT = int(require("PORT"))
DB = {
    "host": require("DB_HOST"),
    "port": int(require("DB_PORT")),
    "dbname": require("DB_NAME"),
    "user": require("DB_USER"),
    "password": require("DB_PASSWORD"),
}


def connect():
    return psycopg.connect(**DB, connect_timeout=5)


def init_db():
    """Wait for the database, then make sure the table and the counter row exist."""
    while True:
        try:
            with connect() as conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS counter "
                    "(id INTEGER PRIMARY KEY, value BIGINT NOT NULL)"
                )
                conn.execute(
                    "INSERT INTO counter (id, value) VALUES (1, 0) ON CONFLICT DO NOTHING"
                )
            print("Database ready", flush=True)
            return
        except psycopg.OperationalError as e:
            print(f"Database not ready, retrying: {e}", flush=True)
            time.sleep(3)


def increment():
    with connect() as conn:
        row = conn.execute(
            "UPDATE counter SET value = value + 1 WHERE id = 1 RETURNING value"
        ).fetchone()
    return row[0] - 1  # the count before this request, so the first pong is 0


def total():
    with connect() as conn:
        return conn.execute("SELECT value FROM counter WHERE id = 1").fetchone()[0]


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            if self.path == "/pingpong":
                self.respond(200, f"pong {increment()}\n".encode())
            elif self.path == "/pings":
                self.respond(200, f"{total()}\n".encode())
            else:
                self.respond(404, b"Not found\n")
        except psycopg.Error as e:
            print(f"Database error: {e}", flush=True)
            self.respond(503, b"Database unavailable\n")


if __name__ == "__main__":
    init_db()
    print(f"Server started in port {PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()