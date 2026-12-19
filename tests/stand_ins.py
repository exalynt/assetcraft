"""Servers that answer as ComfyUI would, since there's no GPU to run a real one."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Server:
    """Answers GET, POST and DELETE with what `get`, `post` and `delete` return."""

    def __init__(self):
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def answer(self, body):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())

            def do_GET(self):
                path, _, query = self.path.partition("?")
                self.answer(outer.get(path, dict(q.split("=") for q in query.split("&") if q)))

            def do_POST(self):
                self.answer(outer.post(self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))

            def do_DELETE(self):
                self.answer(outer.delete(self.path))

            def log_message(self, *args):
                pass

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"127.0.0.1:{self.http.server_port}"

    def __enter__(self):
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.http.shutdown()
        self.http.server_close()


class SomethingElse(Server):
    """A server that isn't ComfyUI."""

    def get(self, path, query):
        return b"hello"


class ComfyUI(Server):
    def __init__(self):
        super().__init__()
        self.records, self.history, self.busy = {}, {}, False

    def job(self, id, client):
        self.history[id] = {"prompt": [len(self.history), id, {}, {"client_id": client}]}

    def has(self, name, job=None, sent=False):
        """A file it knows of, such as temp/one.png. It's on another computer, so nothing here can reach it."""
        place, _, rest = name.partition("/")
        id = str(len(self.records))
        self.records[id] = {"id": id, "name": name.rsplit("/", 1)[1], "loader_path": rest, "size": 1, "job_id": job,
                            "tags": [place, *(["input", "uploaded"] if sent else [])], "metadata": {"file_path": "Q:\\ComfyUI\\" + name.replace("/", "\\")}}

    def names(self):
        return [f"{r['tags'][0]}/{r['loader_path']}" for r in self.records.values()]

    def get(self, path, query):
        if path == "/system_stats":
            return {"system": {"comfyui_version": "1.2.3"}}
        if path == "/queue":
            return {"queue_running": [1] if self.busy else [], "queue_pending": []}
        if path == "/history":
            return self.history
        assert path == "/api/assets", path
        rows = [r for r in self.records.values() if query["tags_all"] in r["tags"]]
        at = int(query.get("after", 0))  # one to a page
        return {"assets": rows[at:at + 1], **({"next_cursor": str(at + 1)} if at + 1 < len(rows) else {})}

    def post(self, path, body):
        assert path == "/history", path
        for job in body["delete"]:
            del self.history[job]
        return {}

    def delete(self, path):
        del self.records[path.rsplit("/", 1)[1]]
        return {}
