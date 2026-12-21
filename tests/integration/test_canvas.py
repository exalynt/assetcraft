"""`assetcraft canvas`, asked as its page asks it."""
import json
import subprocess
import urllib.error
import urllib.request

import numpy as np
import pytest
from games import ROBOT, Game, slides

from assetcraft.sound.samples import write


class Open:
    """The canvas of a game, while it runs."""

    def __init__(self, game):
        self.process = subprocess.Popen([game.command, "canvas", "--no-open", "--port", "0"], cwd=game.root, env=game.env, stdout=subprocess.PIPE, text=True)
        self.url = self.process.stdout.readline().split()[-1]

    def get(self, path, **headers):
        with urllib.request.urlopen(urllib.request.Request(self.url + path, headers=headers), timeout=20) as r:
            return r.read()

    def post(self, path, body, **headers):
        ask = urllib.request.Request(self.url + path, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
        with urllib.request.urlopen(ask, timeout=60) as r:
            return json.loads(r.read())

    def assets(self):
        return {f"{a['object']}/{a['name']}": a for a in json.loads(self.get("/api/game"))["assets"]}

    def refuses(self, how, *args, **headers):
        with pytest.raises(urllib.error.HTTPError) as e:
            how(*args, **headers)
        return e.value.code


@pytest.fixture
def game(game: Game):
    """A robot with a sprite to choose, an animation and a sound, all drafts, in colors that its collection has but for one."""
    game.run('init "Robots"')
    game.replace(".assetcraft/collections/robots.md", "^---$(?=\n\n|\n*\\Z)", "colors: ['#14141e', '#be783c']\n---")
    ROBOT.save(game.root / "robot.png")
    for seed in (1, 2):
        game.made("robot", f"robot-s{seed}.png", (game.root / "robot.png").read_bytes(), kind="image", what="robot", text="a robot", seed=seed)
    game.take("robot/slide", slides(ROBOT, 4, right=2))
    game.run("animate retime robot/slide --speed 1")
    write(game.root / "beep.mp3", np.sin(np.arange(44100) / 20)[:, None] * 0.5, 44100)
    game.made("robot", "beep.mp3", (game.root / "beep.mp3").read_bytes(), kind="sfx", what="beep", text="a beep")
    return game


@pytest.fixture
def canvas(game):
    opened = Open(game)
    yield opened
    opened.process.terminate()
    opened.process.wait(10)


def test_it_has_each_asset_as_the_game_would_show_it(canvas):
    assets = canvas.assets()
    assert {k: a["status"] for k, a in assets.items()} == {"robot/robot": "draft", "robot/slide": "draft", "robot/beep": "draft"}
    sprite, slide, beep = (assets[f"robot/{n}"]["items"] for n in ("robot", "slide", "beep"))
    assert [i["name"] for i in sprite] == ["robot-s1", "robot-s2"] and sprite[0]["off"] == ["#f0f05a"]
    assert (slide[0]["picture"]["w"], len(slide[0]["picture"]["steps"])) == (64, 4)
    assert beep[0]["sound"]["seconds"] == pytest.approx(1, abs=0.1)


def test_it_gives_only_what_is_on_it_and_its_own_page(canvas, game):
    file = canvas.assets()["robot/robot"]["items"][0]["file"]
    assert canvas.get(f"/file/{file}") == (game.root / "robot.png").read_bytes()
    assert b"<div id=\"root\">" in canvas.get("/") and canvas.get("/index.js")
    for path in ("/file/robot.png", "/file/.git/config", "/file/../../etc/passwd", "/../server.py", "/%2e%2e/server.py"):
        assert canvas.refuses(canvas.get, path) == 404


def test_another_site_gets_nothing(canvas):
    assert canvas.refuses(canvas.get, "/api/game", Host="evil.example") == 403
    assert canvas.refuses(canvas.get, "/api/game", Origin="http://evil.example") == 403
    assert canvas.refuses(canvas.post, "/api/throw-away", {"asset": "robot/robot/sprite"}, **{"Content-Type": "text/plain"}) == 403
    assert len(canvas.assets()["robot/robot"]["items"]) == 2


def test_a_version_is_published_into_the_game(canvas, game):
    asset = canvas.assets()["robot/robot"]
    ask = {"asset": asset["id"], "item": asset["items"][1]["id"], "to": "art/robot.png"}
    assert not canvas.post("/api/publish", ask | {"to": "../robot.png"})["ok"]
    assert canvas.post("/api/publish", ask)["ok"]
    assert (game.root / "art/robot.png").is_file() and game.states()["robot/robot"] == "published"
    assets = canvas.assets()
    assert [i["draft"] for i in assets["robot/robot"]["items"]] == [False]
    assert assets["robot/slide"]["to"] == "art/slide.webp", "named as the game names its others"


def test_drafts_are_thrown_away(canvas, game):
    assert canvas.post("/api/throw-away", {"asset": canvas.assets()["robot/slide"]["id"]})["ok"]
    assert "robot/slide" not in game.states() and "robot/robot" in game.states()


def test_where_things_were_put_is_kept_out_of_the_game(canvas, game):
    game.commit()
    canvas.post("/api/layout", {"open": False})
    assert json.loads(canvas.get("/api/layout")) == {"open": False}
    assert not game.changes() and (game.data / "canvas" / "game.json").is_file()


DUEL = """---
assetcraft: scene
id: duel
name: The duel
description: It slides.
size: [100, 90]
objects:
  - {shows: object:robot#slide, at: [40, 80]}
script:
  - robot: {play: slide}
---
"""


def test_a_scene_is_played_with_what_is_tried_in_it_and_nothing_is_written(canvas, game):
    path = game.write(".assetcraft/scenes/duel.md", DUEL)
    [duel] = json.loads(canvas.get("/api/game"))["scenes"]
    [track] = duel["newest"]["script"]["tracks"]
    assert (duel["name"], duel["uses"], duel["collection"]) == ("The duel", ["robot"], "robots")
    assert (duel["id"], track["points"], track["w"]) == ("duel", [[0, 8, 16]], 64) and canvas.get(f"/file/{track['file']}")
    tried = canvas.post("/api/scene", {"scene": "scene:duel", "mode": "newest", "over": {"robot": {"at": [50, 80]}}})
    assert tried["script"]["tracks"][0]["points"] == [[0, 18, 16]] and path.read_text() == DUEL
    assert canvas.refuses(canvas.post, "/api/scene", {"scene": "duel", "mode": "best", "over": {}}) == 400


def test_an_objects_states_are_there_to_play_by_themselves(canvas, game):
    game.write(".assetcraft/objects/robot.md", """---
assetcraft: object
id: robot
name: Robot
description: It slides.
states:
  - id: sliding-away
    pieces:
      - {shows: object:robot#slide}
      - {shows: object:robot#beep, after: 100}
---
""")
    [state] = json.loads(canvas.get("/api/game"))["states"]
    assert (state["ref"], state["name"], state["short"], state["uses"]) == ("object:robot#sliding-away", "Robot sliding away", "sliding away", ["robot"])
    assert state["newest"]["size"] == [64, 64] and [s["at"] for s in state["newest"]["script"]["sounds"]] == [100]
    assert state["published"]["notes"], "nothing of it was published"


def test_where_things_stand_in_a_scene_is_saved_from_it(canvas, game):
    path = game.write(".assetcraft/scenes/duel.md", DUEL)
    assert canvas.post("/api/place", {"scene": "duel", "at": {"robot": [12, 80]}})["ok"]
    assert path.read_text() == DUEL.replace("[40, 80]", "[12, 80]")
    assert not canvas.post("/api/place", {"scene": "duel", "at": {"toad": [12, 80]}})["ok"]
    assert canvas.refuses(canvas.post, "/api/place", {"scene": "duel", "at": {"robot": "left"}}) == 400
    assert canvas.refuses(canvas.post, "/api/place", {"scene": "feud", "at": {}}) == 404


def test_only_what_is_drawn_for_a_scene_is_given_from_outside_the_game(canvas):
    for path in ("/file/.scene/0123456789abcdef0123.webp", "/file/.scene/../settings.json", "/file/.scene/settings.json"):
        assert canvas.refuses(canvas.get, path) == 404
