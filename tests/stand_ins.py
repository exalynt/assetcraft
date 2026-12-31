"""Servers that answer as ComfyUI would, since there's no GPU to run a real one."""
import io
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import av
import numpy as np
from PIL import Image, ImageDraw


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
                body = self.rfile.read(int(self.headers["Content-Length"]))
                self.answer(outer.post(self.path, body if self.headers["Content-Type"].startswith("multipart/") else json.loads(body)))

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


class Painter(ComfyUI):
    """One that draws, as FLUX does: the same for the same words, seed and references, and a little different all over when it changes a picture.

    It draws a robot in many shades on green, with a hand in the color that the words name."""
    COLORS = {"red": (200, 30, 30), "blue": (40, 70, 230), "gray": (130, 130, 135)}
    HAND = (400, 230, 470, 290)

    def __init__(self):
        super().__init__()
        self.sent, self.drawn, self.asked, self.off = {}, {}, [], 0

    def post(self, path, body):
        if path == "/upload/image":
            name = re.search(rb'filename="([^"]+)"', body)[1].decode()
            self.sent[name] = body.split(b"\r\n\r\n", 1)[1].split(b"\r\n------assets", 1)[0]
            return {"name": name}
        if path == "/prompt":
            id = str(len(self.drawn))
            self.asked.append(body["prompt"])
            self.drawn[id] = self.draw(body["prompt"])
            return {"prompt_id": id}
        return super().post(path, body)

    def get(self, path, query):
        if path.startswith("/history/"):
            id = path.rpartition("/")[2]
            return {id: {"status": {"completed": True}, "outputs": {"out": {"images": [{"filename": f"{id}.png", "type": "temp"}]}}}}
        if path == "/view":
            return self.drawn[query["filename"].partition(".")[0]]
        return super().get(path, query)

    def draw(self, graph):
        words, seed = graph["pos"]["inputs"]["text"], graph["noise"]["inputs"]["noise_seed"]
        size = graph["latent"]["inputs"]["width"], graph["latent"]["inputs"]["height"]
        if "ref0" in graph:
            before = Image.open(io.BytesIO(self.sent[graph["ref0"]["inputs"]["image"].removesuffix(" [temp]")])).convert("RGB")
            picture = Image.fromarray((np.asarray(before.resize(size)).astype(int) + 3).clip(0, 255).astype("uint8"))
        else:
            picture = Image.new("RGB", size, (90, 170, 90))
            shades = np.random.default_rng(seed).integers(0, 40, (350, 200, 3)) + [150, 60, 40]
            picture.paste(Image.fromarray(shades.astype("uint8")), (150, 100))
            ImageDraw.Draw(picture).rectangle((350, 240, 400, 280), (60, 60, 70))
        color = next((c for word, c in self.COLORS.items() if word in words), self.COLORS["gray"])
        ImageDraw.Draw(picture).rectangle(self.HAND, color)
        if self.off:  # as on another GPU
            picture = Image.fromarray((np.asarray(picture).astype(int) + self.off).clip(0, 255).astype("uint8"))
        file = io.BytesIO()
        picture.save(file, "png")
        return file.getvalue()


class Animator(Painter):
    """One that makes a clip, as Wan does: the picture it's sent, going right by one of the sprite's pixels in each frame."""

    def draw(self, graph):
        first = Image.open(io.BytesIO(self.sent[graph["first"]["inputs"]["image"].removesuffix(" [temp]")])).convert("RGB")
        frames = []
        for i in range(graph["cond"]["inputs"]["length"]):
            file = io.BytesIO()
            Image.fromarray(np.roll(np.asarray(first), i * 10, 1)).save(file, "png")
            frames.append(file.getvalue())
        return frames

    def get(self, path, query):
        if path.startswith("/history/"):
            id = path.rpartition("/")[2]
            images = [{"filename": f"{id}-{i}.png", "type": "temp"} for i in range(len(self.drawn[id]))]
            return {id: {"status": {"completed": True}, "outputs": {"out": {"images": images}}}}
        if path == "/view":
            id, _, i = query["filename"].partition(".")[0].partition("-")
            return self.drawn[id][int(i)]
        return super().get(path, query)


class Speaker(ComfyUI):
    """One that speaks, as Qwen3-TTS does, and makes sound effects: a tone of its own for each voice or sound that it's told of or given.
    It keeps what it was asked, how many jobs it had been sent each time it was asked whether one was done, and how often it loaded
    the voice model, which it keeps, as the node does, by the attention that it picked: "auto" picks "sdpa", and isn't "sdpa" the next time."""

    def __init__(self):
        super().__init__()
        self.asked, self.sent, self.loads, self.loaded, self.waited = [], {}, 0, None, []

    def post(self, path, body):
        if path == "/upload/image":
            name = re.search(rb'filename="([^"]+)"', body)[1].decode()
            self.sent[name] = body
            return {"name": name}
        if path == "/prompt":
            self.asked.append(body["prompt"])
            if "tts" in body["prompt"]:
                told = body["prompt"]["tts"]["inputs"]
                if self.loaded != told["attention"]:
                    self.loads += 1
                self.loaded = None if told["unload_model_after_generate"] else "sdpa"
            return {"prompt_id": str(len(self.asked) - 1)}
        return super().post(path, body)

    def get(self, path, query):
        if path.startswith("/history/"):
            id = path.rpartition("/")[2]
            self.waited.append(len(self.asked))
            return {id: {"status": {"completed": True}, "outputs": {"out": {"audio": [{"filename": f"{id}.flac", "type": "temp"}]}}}}
        if path == "/view":
            graph = self.asked[int(query["filename"].partition(".")[0])]
            told = (("ref", "audio"), ("tts", "instruct"), ("sound", "audio"), ("pos", "text"))
            who = next(graph[node]["inputs"][key] for node, key in told if node in graph)
            return self.tone(200 + sum(who.encode()) % 400)
        return super().get(path, query)

    @staticmethod
    def tone(hertz, seconds=2, rate=24000):
        file = io.BytesIO()
        with av.open(file, "w", format="flac") as out:
            stream = out.add_stream("flac", rate=rate, layout="mono")
            sound = (np.sin(np.arange(seconds * rate) * 2 * np.pi * hertz / rate) * 8000).astype("int16").reshape(1, -1)
            frame = av.AudioFrame.from_ndarray(sound, format="s16", layout="mono")
            frame.sample_rate, frame.pts = rate, 0
            out.mux(stream.encode(frame))
            out.mux(stream.encode(None))
        return file.getvalue()
