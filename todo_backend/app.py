import json
import logging
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("todo-backend")


def require(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Missing required environment variable: {name}")
    return value


PORT = int(require("PORT"))
MAX_TODO_LENGTH = int(require("MAX_TODO_LENGTH"))
LOG_TEXT_LIMIT = int(require("LOG_TEXT_LIMIT"))
INITIAL_TODOS = [t.strip() for t in os.environ.get("INITIAL_TODOS", "").splitlines() if t.strip()]
DB = {
    "host": require("DB_HOST"),
    "port": int(require("DB_PORT")),
    "dbname": require("DB_NAME"),
    "user": require("DB_USER"),
    "password": require("DB_PASSWORD"),
}


def preview(text):
    """Quoted and escaped, and cut to LOG_TEXT_LIMIT characters."""
    shown = json.dumps(text[:LOG_TEXT_LIMIT], ensure_ascii=False)
    return shown + "..." if len(text) > LOG_TEXT_LIMIT else shown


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
            log.info("Database ready")
            return
        except psycopg.OperationalError as e:
            log.warning("Database not ready, retrying: %s", e)
            time.sleep(3)


def list_todos():
    with connect() as conn:
        return [row[0] for row in conn.execute("SELECT todo FROM todos ORDER BY id")]


def add_todo(todo):
    with connect() as conn:
        conn.execute("INSERT INTO todos (todo) VALUES (%s)", (todo,))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # logs every request, e.g.: request client=10.42.0.9 "POST /todos HTTP/1.1" 400 -
        log.info("request client=%s %s", self.address_string(), fmt % args)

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
            log.error("todos_list_failed reason=database error=%s", e)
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
            log.warning("todo_rejected reason=invalid_body")
            self.send_json(400, {"error": "body must be JSON like {\"todo\": \"text\"}"})
            return

        todo = todo.strip()
        if not todo:
            log.warning("todo_rejected reason=empty")
            self.send_json(400, {"error": "todo must not be empty"})
            return
        if len(todo) > MAX_TODO_LENGTH:
            log.warning(
                "todo_rejected reason=too_long length=%d max=%d todo=%s",
                len(todo), MAX_TODO_LENGTH, preview(todo),
            )
            self.send_json(400, {"error": f"todo must be at most {MAX_TODO_LENGTH} characters"})
            return

        try:
            add_todo(todo)
        except psycopg.Error as e:
            log.error("todo_failed reason=database error=%s", e)
            self.send_json(503, {"error": "database unavailable"})
            return
        log.info("todo_accepted length=%d todo=%s", len(todo), preview(todo))
        self.send_json(201, {"todo": todo})


if __name__ == "__main__":
    init_db()
    log.info("Server started in port %d", PORT)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()