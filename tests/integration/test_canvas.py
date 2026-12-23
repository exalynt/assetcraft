"""`assetcraft canvas`, asked as its page asks it."""
import http.client
import json
import os
import subprocess
import time
import urllib.error
import urllib.request

import numpy as np
import pytest
from games import ROBOT, Game, slides
from street import OBJECT, ROBOT_MD, SCENE, STREET

from assetcraft.sound.samples import write


class Open:
    """The canvas of a game, while it runs."""

    def __init__(self, game, *more):
        line = [game.command, "canvas", "--no-open", *(more or ("--port", "0"))]
        self.process = subprocess.Popen(line, cwd=game.root, env=game.env, stdout=subprocess.PIPE, text=True)
        self.url = self.process.stdout.readline().split()[-1].rstrip("/")

    def get(self, path, **headers):
        with urllib.request.urlopen(urllib.request.Request(self.url + path, headers=headers), timeout=20) as r:
            return r.read()

    def post(self, path, body, **headers):
        ask = urllib.request.Request(self.url + path, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
        with urllib.request.urlopen(ask, timeout=60) as r:
            return json.loads(r.read())

    def publish(self, body):
        """What came of each, once it's all over."""
        ask = urllib.request.Request(self.url + "/api/publish", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(ask, timeout=60) as r:
            self.steps = [json.loads(line) for line in r]
        return [s for s in self.steps if "doing" not in s]

    def assets(self):
        return {f"{a['object']}/{a['name']}": a for a in json.loads(self.get("/api/game"))["assets"]}

    def refuses(self, how, *args, **headers):
        with pytest.raises(urllib.error.HTTPError) as e:
            how(*args, **headers)
        return e.value.code


@pytest.fixture
def game(game: Game):
    """A robot with a sprite to choose, an animation and a sound, all drafts."""
    game.run('init "Robots"')
    game.replace(".assetcraft/project.md", "^# export: .*", "export: art/{object}/{asset}")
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
    assert [i["name"] for i in sprite] == ["robot-s1", "robot-s2"]
    assert len(slide[0]["picture"]["steps"]) == 4
    assert beep[0]["sound"]["seconds"] == pytest.approx(1, abs=0.1)


def test_it_has_the_collections_an_object_is_in_and_where_its_copies_go(canvas, game):
    game.write(".assetcraft/collections/enemies.md", "---\nassetcraft: collection\nid: enemies\nname: Enemies\ndescription: All that fight\n---\n")
    game.write(".assetcraft/objects/robot.md", "---\nassetcraft: object\nid: robot\nname: Robot\ndescription: A robot\ncollections: [collection:enemies]\n"
                                              "export: art/{asset}\n---\n")
    page = json.loads(canvas.get("/api/game"))
    assert (page["name"], page["collections"]) == ("Robots", [{"id": "enemies", "name": "Enemies"}])
    assert page["objects"][0]["collections"] == ["enemies"]
    assert canvas.assets()["robot/slide"]["to"] == "art/slide"


def test_it_gives_only_what_is_on_it_and_its_own_page(canvas, game):
    file = canvas.assets()["robot/robot"]["items"][0]["file"]
    assert canvas.get(f"/file/{file}") == (game.root / "robot.png").read_bytes()
    assert b"<div id=\"root\">" in canvas.get("/") and canvas.get("/index.js")
    for path in ("/file/robot.png", "/file/.git/config", "/file/../../etc/passwd", "/../server.py", "/%2e%2e/server.py", "/file/.scene/../settings.json"):
        assert canvas.refuses(canvas.get, path) == 404


def test_another_site_gets_nothing(canvas):
    assert canvas.refuses(canvas.get, "/api/game", Host="evil.example") == 403
    assert canvas.refuses(canvas.get, "/api/game", Origin="http://evil.example") == 403
    assert canvas.refuses(canvas.post, "/api/throw-away", {"asset": "robot/robot/sprite"}, **{"Content-Type": "text/plain"}) == 403
    assert len(canvas.assets()["robot/robot"]["items"]) == 2


def picks(canvas, **versions):
    """What the review sends for these assets of the robot, each with which of its versions."""
    assets = canvas.assets()
    return {"picks": [{"asset": assets[f"robot/{name}"]["id"], "item": assets[f"robot/{name}"]["items"][n]["id"]} for name, n in versions.items()]}


def test_what_is_picked_is_published_into_the_game(canvas, game):
    assert canvas.assets()["robot/robot"]["to"] == "art/robot/robot"
    done = canvas.publish(picks(canvas, robot=1, beep=0, slide=0))
    assert all(d["ok"] for d in done) and [d["to"] for d in done] == [["art/robot/robot.png"], ["art/robot/beep.mp3"], ["art/robot/slide.webp"]]
    assert (game.root / "art/robot/robot.png").is_file() and set(game.states().values()) == {"published"}
    assert [i["draft"] for i in canvas.assets()["robot/robot"]["items"]] == [False]


def test_a_copy_that_cannot_be_had_back_stays_until_it_is_replaced(canvas, game):
    game.write("art/robot/robot.png", "mine")
    robot, beep = canvas.publish(picks(canvas, robot=0, beep=0))
    assert (robot["ok"], robot["to"], robot["left"]) == (True, [], {"art/robot/robot.png": "taken"}) and beep["to"] == ["art/robot/beep.mp3"]
    assert game.read("art/robot/robot.png") == "mine" and game.states()["robot/robot"] == "published"
    said = canvas.post("/api/replace", {"asset": robot["asset"]})
    assert (said["ok"], said["to"], said["left"]) == (True, ["art/robot/robot.png"], {})
    assert (game.root / "art/robot/robot.png").read_bytes() == (game.root / "robot.png").read_bytes()


def test_what_cannot_be_published_does_not_stop_the_rest(canvas, game):
    game.write(".assetcraft/published/robot/beep.mp3", "mine")
    robot, beep = canvas.publish(picks(canvas, beep=0, robot=0))
    assert robot["ok"] and not beep["ok"]
    assert (game.states()["robot/robot"], game.states()["robot/beep"]) == ("published", "draft")


def test_all_of_it_is_published_when_the_page_is_closed_before_that(canvas, game):
    body = json.dumps(picks(canvas, robot=0, beep=0, slide=0)).encode()
    page = http.client.HTTPConnection(canvas.url.split("//")[1], timeout=20)
    page.request("POST", "/api/publish", body, {"Content-Type": "application/json"})
    answer = page.getresponse()
    assert "doing" in json.loads(answer.readline())
    answer.close()
    page.close()
    until = time.monotonic() + 30
    while set(game.states().values()) != {"published"} and time.monotonic() < until:
        time.sleep(0.2)
    assert set(game.states().values()) == {"published"}


def test_nothing_is_published_when_one_of_them_is_gone(canvas, game):
    ask = picks(canvas, beep=0, robot=0)
    ask["picks"][0]["item"] = "robot/beep/sfx@--yes"
    assert canvas.refuses(canvas.post, "/api/publish", ask) == 404 and "published" not in game.states().values()
    assert canvas.refuses(canvas.post, "/api/publish", {"picks": []}) == 400


def test_drafts_are_thrown_away(canvas, game):
    assert canvas.post("/api/throw-away", {"asset": canvas.assets()["robot/slide"]["id"]})["ok"]
    assert "robot/slide" not in game.states() and "robot/robot" in game.states()


def test_where_things_were_put_is_kept_out_of_the_game(canvas, game):
    game.commit()
    assert canvas.post("/api/board", {"id": "main", "layout": {"pos": {}}, "view": {"zoom": 2}})["there"]
    assert json.loads(canvas.get("/api/boards"))["boards"] == [{"id": "main", "name": "Main", "layout": {"pos": {}}, "view": {"zoom": 2}, "wants": []}]
    assert not game.changes() and game.kept_here("canvas").with_suffix(".json").is_file()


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
    assert (duel["id"], duel["uses"]) == ("duel", ["robot"]) and canvas.get(f"/file/{track['file']}")
    tried = canvas.post("/api/scene", {"scene": "scene:duel", "mode": "newest", "over": {"robot": {"at": [50, 80]}}})
    assert tried["script"]["tracks"][0]["points"] != track["points"] and path.read_text() == DUEL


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
    assert (state["ref"], state["uses"]) == ("object:robot#sliding-away", ["robot"])
    assert [s["at"] for s in state["newest"]["script"]["sounds"]] == [100] and not state["published"]["script"]["sounds"]


def test_where_things_stand_in_a_scene_is_saved_from_it(canvas, game):
    path = game.write(".assetcraft/scenes/duel.md", DUEL)
    assert canvas.post("/api/place", {"scene": "duel", "at": {"robot": [12, 80]}})["ok"]
    assert path.read_text() == DUEL.replace("[40, 80]", "[12, 80]")


def test_a_state_is_played_with_what_is_tried_in_it_and_then_written(canvas, game):
    path = game.write(".assetcraft/objects/robot.md", SLIDING)
    ask = {"state": "object:robot#sliding", "over": {"beep": {"after": "slide.there - 20"}, "slide": {"cues": {"there": 3}}}}
    tried = canvas.post("/api/state", {**ask, "mode": "newest"})
    assert [s["at"] for s in tried["script"]["sounds"]] == [259] and path.read_text() == SLIDING
    assert canvas.post("/api/tune", ask)["ok"]
    assert path.read_text() == SLIDING.replace("there: 1", "there: 3").replace("after: 100", "after: slide.there - 20")


SLIDING = """---
assetcraft: object
id: robot
name: Robot
description: It slides.
assets:
  - {id: slide, type: animation, cues: {there: 1}}
states:
  - id: sliding
    pieces:
      - {shows: object:robot#slide}
      - {shows: object:robot#beep, after: 100}
---
"""


def test_an_asset_is_deleted_once_nothing_uses_it(canvas, game):
    game.write(".assetcraft/objects/robot.md", SLIDING)
    beep = {"asset": canvas.assets()["robot/beep"]["id"]}
    assert canvas.post("/api/would-delete", beep)["uses"] == ["object:robot#sliding"] and not canvas.post("/api/delete", beep)["ok"]
    game.replace(".assetcraft/objects/robot.md", "      - {shows: object:robot#beep, after: 100}\n", "")
    said = canvas.post("/api/would-delete", beep)
    assert not said["uses"] and game.states()["robot/beep"] == "draft"
    assert canvas.post("/api/delete", beep)["ok"] and "robot/beep" not in game.states()


# ---------------------------------------------------------------- changing what's in the docs


@pytest.fixture
def written(game):
    game.write(OBJECT, ROBOT_MD)
    game.write(SCENE, STREET)
    return game


@pytest.fixture
def edited(written, canvas):
    return canvas


def test_whatever_is_edited_is_written_and_undone(edited, written):
    """Each kind of edit, one after the other, and then all of them back."""
    more = [{"shows": "object:robot#slide"}, {"shows": "object:robot#beep", "after": "slide.there"}, {"shows": "object:robot#beep", "after": 100}]
    edits = [{"do": "new", "what": "object:lamp", "says": {"name": "Lamp", "description": "It glows."}},
             {"do": "change", "what": "object:robot#sliding", "says": {"pieces": more}},
             {"do": "balance", "volumes": {"robot/beep": 0.45}},
             {"do": "rename", "what": "object:robot#sliding", "to": "object:robot#gliding"},
             {"do": "delete", "what": "scene:street"}]
    was, done = docs_of(written), []
    for edit in edits:
        before = docs_of(written)
        did = edited.post("/api/edit", edit)
        assert did["ok"] and docs_of(written) != before, edit
        done.append(did["undo"])
    for number in reversed(done):
        assert edited.post("/api/undo", {"undo": number})["ok"]
    assert docs_of(written) == was


def docs_of(game):
    return {p.name: p.read_text() for p in (game.root / ".assetcraft").rglob("*.md")}


def test_what_somebody_else_changed_since_is_not_undone(edited, written):
    did = edited.post("/api/edit", {"do": "change", "what": "object:robot", "says": {"name": "Tin"}})
    written.replace(OBJECT, "It slides", "It rolls")
    mine = written.read(OBJECT)
    assert not edited.post("/api/undo", {"undo": did["undo"]})["ok"] and written.read(OBJECT) == mine


def test_what_makes_no_sense_is_not_edited(edited, written):
    was = docs_of(written)
    for body in ({}, {"do": "new", "what": "../x", "says": {}}, {"do": "balance", "volumes": {"--yes": 1}}):
        assert edited.refuses(edited.post, "/api/edit", body) == 400
    assert docs_of(written) == was


# ---------------------------------------------------------------- links to it


def stop(canvas):
    canvas.process.terminate()
    canvas.process.wait(10)


def boards_of(canvas):
    return {b["id"]: b for b in json.loads(canvas.get("/api/boards"))["boards"]}


def test_a_link_puts_anything_there_is_on_a_board_of_the_running_canvas(edited, written):
    whats = "robot robot/slide object:robot#sliding scene:street .assetcraft/drafts/robot/robot-s2.png"
    link = written.run(f'link {whats} --board "Robot options"').splitlines()[-1].split(": ")[-1]
    written.run('link robot/beep --board "Robot options"')
    [board] = [b for id, b in boards_of(edited).items() if id != "main"]
    assert link == f"{edited.url}/#board:robot-options" and (board["name"], board["fresh"]) == ("Robot options", True)
    assert board["wants"] == ["robot", "robot/slide", "robot/sliding", "scene:street", "robot/robot@robot-s2", "robot/beep"]
    written.run("link --review robot")
    assert boards_of(edited)["review-of-robot"]["wants"] == ["review:robot"]


def test_looking_at_something_or_making_it_ends_with_the_link_to_its_board(canvas, game):
    game.run('link robot/slide --board "Slides"')
    said = f"for the user, on the board Slides: {canvas.url}/#board:slides"
    assert game.run("look robot/slide").splitlines()[-1] == game.run("animate retime robot/slide --speed 2").splitlines()[-1] == said
    assert "`assetcraft link robot/beep --board <name>`" in game.run("look robot/beep").splitlines()[-1]


def test_a_link_starts_the_canvas_opened_at_its_board_until_it_is_stopped(game, tmp_path):
    opened, browser = tmp_path / "opened", tmp_path / "browser"
    browser.write_text(f'#!/bin/sh\necho "$1" >> {opened}\n')
    browser.chmod(0o755)
    env = {"ASSETCRAFT_CANVAS": None, "BROWSER": browser}
    try:
        url = game.run('link robot/robot robot/slide --board "Robot options"', env).splitlines()[-1].split(": ")[-1]
        game.run('link robot/beep --board "Robot options"', env)  # it's running now, so the page shows it by itself
    finally:
        game.run("canvas --stop")
    assert url.endswith("/#board:robot-options") and opened.read_text().splitlines() == [url]
    assert "http" not in game.run("link robot/slide", env | {"ASSETCRAFT_CANVAS": "off"})


def test_nothing_starts_it_when_it_is_off_and_what_is_made_says_how_to_have_the_link(game):
    for line in ("link robot/slide", "look robot/slide"):
        assert "http" not in game.run(line)
    assert "`assetcraft link robot/slide --board <name>`" in game.run("animate retime robot/slide --speed 2").splitlines()[-1]
    assert not game.kept_here("canvas").with_suffix(".port").exists()


def test_it_has_the_same_address_the_next_time(game):
    port = str(20000 + os.getpid() % 10000)  # none that the system gives out by itself, which another test could get in between
    first = Open(game, "--port", port)
    stop(first)
    again = Open(game, "--show", "robot/slide")
    try:
        assert again.url == f"{first.url}/#board:robot-slide" and f":{port}" in first.url
    finally:
        stop(again)
