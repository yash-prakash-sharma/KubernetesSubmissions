import json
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
MAX_TODO_LENGTH = int(require("MAX_TODO_LENGTH"))
INITIAL_TODOS = [t.strip() for t in os.environ.get("INITIAL_TODOS", "").splitlines() if t.strip()]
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
    while True:
        try:
            with connect() as conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS todos "
                    "(id SERIAL PRIMARY KEY, todo TEXT NOT NULL)"
                )
                count = conn.execute("SELECT COUNT(*) FROM todos").fetchone()[0]
                if count == 0:
                    for todo in INITIAL_TODOS:
                        conn.execute("INSERT INTO todos (todo) VALUES (%s)", (todo,))
            print("Database ready", flush=True)
            return
        except psycopg.OperationalError as e:
            print(f"Database not ready, retrying: {e}", flush=True)
            time.sleep(3)


def list_todos():
    with connect() as conn:
        return [row[0] for row in conn.execute("SELECT todo FROM todos ORDER BY id")]


def add_todo(todo):
    with connect() as conn:
        conn.execute("INSERT INTO todos (todo) VALUES (%s)", (todo,))


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/todos":
            self.send_json(404, {"error": "not found"})
            return
        try:
            self.send_json(200, list_todos())
        except psycopg.Error as e:
            print(f"Database error: {e}", flush=True)
            self.send_json(503, {"error": "database unavailable"})

    def do_POST(self):
        if self.path != "/todos":
            self.send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length))
            todo = payload["todo"]
            if not isinstance(todo, str):
                raise ValueError("todo must be a string")
        except (ValueError, KeyError, TypeError):
            self.send_json(400, {"error": "body must be JSON like {\"todo\": \"text\"}"})
            return
        todo = todo.strip()
        if not todo or len(todo) > MAX_TODO_LENGTH:
            self.send_json(400, {"error": f"todo must be 1-{MAX_TODO_LENGTH} characters"})
            return
        try:
            add_todo(todo)
        except psycopg.Error as e:
            print(f"Database error: {e}", flush=True)
            self.send_json(503, {"error": "database unavailable"})
            return
        print(f"Added todo: {todo}", flush=True)
        self.send_json(201, {"todo": todo})


if __name__ == "__main__":
    init_db()
    print(f"Server started in port {PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()