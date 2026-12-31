"""Takes back what was changed in the docs while the canvas is open, and what a version is called. It's how they were before that, as long as nothing
else changed them since."""
import re
import threading
import time

import yaml

from ..project.manifest import write_manifest
from ..shared.docs import FRONT, files

MOST = 200  # changes that it keeps


class Undo:
    def __init__(self, root):
        self.root, self.lock, self.kept = root, threading.Lock(), {}
        # Its numbers go on from the time, so that a page that was open before the canvas started again never takes back another change by an old one.
        self.first = self.last = int(time.time() * 1000)

    def now(self, also=()):
        return {path: path.read_bytes() for path in [*files(self.root), *also] if path.is_file()}

    def of(self, change, also=()):
        """Make the change, and say what to call to undo it, if it changed anything. `also` are files beside the docs that it can change."""
        with self.lock:
            before = self.now(also)
            said, after = change(), self.now(also)
            files = {p: (before.get(p), after.get(p)) for p in {*before, *after} if before.get(p) != after.get(p)}
            if not said["ok"] or not files:
                return {**said, "undo": None}
            self.last += 1
            self.kept[self.last] = files
            self.kept.pop(self.last - MOST, None)
            return {**said, "undo": self.last}

    def back(self, n):
        """All of a change, or nothing of it."""
        with self.lock:
            files = self.kept.get(n) if isinstance(n, int) else None
            if not files:
                before = isinstance(n, int) and n <= self.first
                return {"ok": False, "said": "That can't be undone anymore" + (", since the canvas was started again." if before else ".")}
            now = self.now(files)
            if odd := [p for p, (_, after) in files.items() if not alike(now.get(p), after)]:
                return {"ok": False, "said": f"{odd[0].name} was changed since, so that can't be undone here anymore."}
            for path, (before, _) in files.items():
                if before is None:
                    path.unlink()
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(before)
            del self.kept[n]
            write_manifest()  # the canvas runs in the project, as a command does
            return {"ok": True, "said": ""}


def alike(a, b):
    """Whether two texts of a doc say the same. Changing something and changing it back can leave a space where there was none."""
    return a == b or None not in (a, b) and said(a) == said(b)


def said(data):
    text = data.decode("utf-8")
    front = FRONT.match(text)
    try:
        return (yaml.safe_load(front[1]), re.findall(r"(?:^|\s)#.*", front[1]), text[front.end():]) if front else text
    except yaml.YAMLError:
        return text
