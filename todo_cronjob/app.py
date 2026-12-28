import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


def require(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Missing required environment variable: {name}")
    return value


WIKI_RANDOM_URL = require("WIKI_RANDOM_URL")
TODO_BACKEND_URL = require("TODO_BACKEND_URL")
USER_AGENT = require("USER_AGENT")
MAX_TODO_LENGTH = int(require("MAX_TODO_LENGTH"))
MAX_ATTEMPTS = int(require("MAX_ATTEMPTS"))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Don't follow redirects, so we can read the Location header ourselves."""

    def redirect_request(self, *args, **kwargs):
        return None


opener = urllib.request.build_opener(NoRedirect)


def random_article_url():
    req = urllib.request.Request(WIKI_RANDOM_URL, headers={"User-Agent": USER_AGENT})
    try:
        opener.open(req, timeout=10)
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            location = e.headers.get("Location")
            if location:
                return urllib.parse.urljoin(WIKI_RANDOM_URL, location)
        raise
    raise RuntimeError("Expected a redirect from the random article URL")


def main():
    for attempt in range(1, MAX_ATTEMPTS + 1):
        todo = f"Read {random_article_url()}"
        if len(todo) <= MAX_TODO_LENGTH:
            break
        print(f"Attempt {attempt}: todo is {len(todo)} characters, picking another", flush=True)
    else:
        sys.exit("Could not find an article whose URL fits in a todo")

    body = json.dumps({"todo": todo}).encode()
    req = urllib.request.Request(
        TODO_BACKEND_URL,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        print(f"Created todo: {todo} (status {resp.status})", flush=True)


if __name__ == "__main__":
    main()