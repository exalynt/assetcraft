"""A game to run assetcraft in, and what a GPU would have made for it."""
import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from assetcraft.shared.files import NAME_FILE, keep_name, name_here
from assetcraft.shared.kept import record_at, source_file

OURS = ("COMFYUI_URL", "PIXELFX_DIR", "ASSETCRAFT_HOME", "CLAUDE_CONFIG_DIR", "BROWSER")  # what would change how the command behaves here

# Where nothing can answer, and any computer says so at once. A closed port of this one's isn't refused everywhere: in WSL2 it can take a minute.
NOWHERE = "http://255.255.255.255:9"


class Game:
    def __init__(self, root, home, command, **env):
        self.root, self.home, self.command, self.more = root, home, command, env
        self.env = {k: v for k, v in os.environ.items() if k not in OURS and not k.endswith(("_ACCESS_KEY_ID", "_SECRET_ACCESS_KEY", "_SESSION_TOKEN"))} | {
            "HOME": str(home), "ASEPRITE_PATH": "/not/here", "COMFYUI_URL": NOWHERE, "ASSETCRAFT_CANVAS": "off",  # a test that wants it starts it
            **{f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER") for what, value in (("NAME", "test"), ("EMAIL", "test@example.com"))},
            **{k: str(v) for k, v in env.items()}}
        home.mkdir(parents=True, exist_ok=True)
        if not root.exists():
            root.mkdir(parents=True)
            self.git("init", "-q")

    def copy(self, to):
        """The same game and home somewhere else, for a test to change."""
        shutil.copytree(self.root, to / self.root.name, symlinks=True)
        shutil.copytree(self.home, to / "home", symlinks=True)
        return Game(to / self.root.name, to / "home", self.command, **self.more)

    def elsewhere(self, to):
        """What git has of it, on another computer."""
        subprocess.run(["git", "clone", "-q", self.root, to / self.root.name], check=True, env=self.env)
        return Game(to / self.root.name, to / "home", self.command, **self.more)

    # ---- running things in it

    def call(self, line, env=None):
        """Run `assetcraft <line>`, whatever comes of it. A variable that's None isn't there."""
        env = {k: str(v) for k, v in (self.env | (env or {})).items() if v is not None}
        r = subprocess.run([self.command, *shlex.split(line)], cwd=self.root, env=env, capture_output=True, text=True)
        print(f"$ assetcraft {line}\n{r.stdout}{r.stderr}")  # pytest shows it when the test fails
        assert "Traceback" not in r.stderr, f"assetcraft {line} crashed"
        return r

    def run(self, line, env=None):
        """What it prints. It has to work."""
        r = self.call(line, env)
        assert r.returncode == 0, f"assetcraft {line} exited {r.returncode}"
        return r.stdout

    def refuses(self, line, env=None):
        """It has to say no by itself, and not break. What it says is up to the command, so no test gets that."""
        r = self.call(line, env)
        assert r.returncode in (1, 2) and "Traceback" not in r.stderr, f"assetcraft {line} should have refused, and exited {r.returncode}"

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, capture_output=True, text=True, check=True).stdout

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "as it is", "--allow-empty")

    def changes(self, *paths):
        """What git says is different from what's committed, a line for each file."""
        return self.git("status", "--porcelain", "-uall", "--", *paths).splitlines()

    # ---- its files

    @property
    def data(self):
        """What assetcraft keeps on this computer."""
        return self.home / ".local" / "share" / "assetcraft"

    def kept_here(self, kind):
        """What it keeps there of this game's own, such as its takes."""
        return self.data / kind / name_here(self.root)

    def draft_folder(self, object):
        return self.root / ".assetcraft" / "drafts" / object

    def sources(self, object):
        return self.root / ".assetcraft" / "sources" / object

    def drafts(self):
        """Every file that's being tried, of any object."""
        return self.files("drafts")

    def record(self, name, kind):
        """What's written down of a published asset."""
        object, what = name.split("/")
        return record_at(self.root, object, kind, what)

    def source(self, name, kind, file):
        """Where a file that it's made from is, from the game's folder."""
        return source_file(self.root, self.record(name, kind), file).relative_to(self.root).as_posix()

    def files(self, place):
        """Everything in one of assetcraft's own folders: drafts, published or sources."""
        folder = self.root / ".assetcraft" / place
        return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and p.name != NAME_FILE)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def read(self, name):
        return (self.root / name).read_text()

    def replace(self, name, old, new):
        text = self.read(name)
        assert re.search(old, text, re.M), f"{name} has no {old}"
        self.write(name, re.sub(old, new, text, count=1, flags=re.M))

    def states(self):
        """What `list` says of each asset."""
        return {a["name"]: a["status"] for o in json.loads(self.run("list --json"))["objects"] for a in o["assets"]}

    def moment(self, scene, at=0):
        """The colors of a scene at one moment, as its preview draws it."""
        folder = self.root / "look"
        self.run(f"scene preview {scene} --at {at} -o {folder}")
        return pixels(folder / f"{self.root.name}-{scene}-moments.png")[14:]  # under the time

    # ---- what a GPU would have made

    def made(self, object, name, data, **entry):
        """A draft as a model leaves it, with its line in the log."""
        keep_name(self.root)
        folder = self.draft_folder(object)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(data)
        with (folder / "prompts.jsonl").open("a") as f:
            f.write(json.dumps({"file": name, **entry}) + "\n")

    def take(self, name, frames, sprite="sprite.png", number=1, plan=None):
        """A clip of Wan's, with its first frame as the sprite it was made from."""
        keep_name(self.root)
        folder = self.kept_here("takes") / name / str(number)
        folder.mkdir(parents=True)
        frames = [np.asarray(f) for f in frames]
        Image.fromarray(frames[0]).save(folder / "sprite.png")
        np.save(folder / "drawings.npy", np.array(frames))
        plan = plan or [[i, 3] for i in range(len(frames))]
        (folder / "settings.json").write_text(json.dumps({"name": name, "kind": "change", "size": len(frames[0]), "sprite": str(sprite),
                                                          "drawings": len(plan), "effects": [], "plan": plan}))
        return folder


def blocks(*colored, size=(64, 64)):
    """A picture of plain boxes: a color, and where it is."""
    picture = Image.new("RGBA", size)
    for color, box in colored:
        picture.paste((*color, 255), box)
    return picture


def slides(picture, count, right=0, up=0):
    """It moves by so many pixels in each frame."""
    return [np.roll(np.asarray(picture), (-up * i, right * i), (0, 1)) for i in range(count)]


def pixels(path):
    return np.asarray(Image.open(path).convert("RGBA")).astype(int)


def same(a, b):
    """Whether two files are the same, to the byte."""
    return Path(a).read_bytes() == Path(b).read_bytes()


ROBOT = blocks(((20, 20, 30), (16, 24, 40, 60)), ((190, 120, 60), (18, 26, 38, 58)), ((240, 240, 90), (21, 30, 25, 34)))
