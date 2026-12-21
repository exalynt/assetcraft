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
    """A robot with a sprite to choose, an animation and a sound, all drafts, in colors that the project has but for one."""
    game.run('init "Robots"')
    game.replace(".assetcraft/project.md", "^# export: .*", "colors: ['#14141e', '#be783c']\nexport: art/{object}/{asset}")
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
    for path in ("/file/robot.png", "/file/.git/config", "/file/../../etc/passwd", "/../server.py", "/%2e%2e/server.py"):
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
    assert [(d["asset"], d["ok"], d["to"], d["left"], d["said"]) for d in done] == [
        ("robot/robot/sprite", True, ["art/robot/robot.png"], {}, ""), ("robot/beep/sfx", True, ["art/robot/beep.mp3"], {}, ""),
        ("robot/slide/animation", True, ["art/robot/slide.webp"], {}, "")]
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


def test_what_cannot_be_published_says_why_and_the_rest_is(canvas, game):
    game.write(".assetcraft/published/robot/beep.mp3", "mine")
    robot, beep = canvas.publish(picks(canvas, beep=0, robot=0))
    assert robot["ok"] and not beep["ok"] and "changed by hand" in beep["said"]
    assert (game.states()["robot/robot"], game.states()["robot/beep"]) == ("published", "draft")


def test_it_says_when_each_begins_and_what_came_of_it(canvas):
    canvas.publish(picks(canvas, beep=0, robot=0))
    assert [(s["asset"], s.get("doing"), s.get("ok")) for s in canvas.steps] == [
        ("robot/robot/sprite", True, None), ("robot/robot/sprite", None, True), ("robot/beep/sfx", True, None), ("robot/beep/sfx", None, True)]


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
    canvas.post("/api/layout", {"view": {"zoom": 2}})
    assert json.loads(canvas.get("/api/layout")) == {"view": {"zoom": 2}}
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
    assert (duel["name"], duel["uses"]) == ("The duel", ["robot"])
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


def test_a_state_is_played_with_what_is_tried_in_it_and_then_written(canvas, game):
    path = game.write(".assetcraft/objects/robot.md", SLIDING)
    ask = {"state": "object:robot#sliding", "over": {"beep": {"after": "slide.there - 20", "volume": 1}, "slide": {"cues": {"there": 3}}}}
    [state] = json.loads(canvas.get("/api/game"))["states"]
    assert (state["newest"]["pieces"][0]["numbers"], state["newest"]["pieces"][0]["cues"]) == ([0, 1, 2, 3], {"there": 93})
    tried = canvas.post("/api/state", {**ask, "mode": "newest"})
    assert ([s["at"] for s in tried["script"]["sounds"]], [p["comes"] for p in tried["pieces"]]) == ([259], [0, 259]) and path.read_text() == SLIDING
    assert canvas.post("/api/tune", ask)["ok"]
    assert path.read_text() == SLIDING.replace("there: 1", "there: 3").replace("{shows: object:robot#beep, after: 100}",
                                                                             "{shows: object:robot#beep, volume: 1, after: slide.there - 20}")
    assert canvas.post("/api/tune", {**ask, "over": {"beep": {"after": None, "volume": None}}})["ok"] and "{shows: object:robot#beep}" in path.read_text()
    sways = {"slide": {"turn": 5, "sways": {"by": [0, 2], "ms": 900}}}
    assert canvas.post("/api/state", {**ask, "over": sways, "mode": "newest"})["pieces"][0]["sways"] == {"by": [0, 2], "ms": 900}
    assert canvas.post("/api/tune", {**ask, "over": sways})["ok"] and "slide, turn: 5, sways: {by: [0, 2], ms: 900}}" in path.read_text()
    assert canvas.post("/api/tune", {**ask, "over": {"slide": {"sways": {"by": None, "turn": 1.5}}}})["ok"]
    assert "sways: {ms: 900, turn: 1.5}}" in path.read_text()
    assert canvas.post("/api/tune", {**ask, "over": {"slide": {"turn": None, "sways": None}}})["ok"] and "sways" not in path.read_text()
    assert not canvas.post("/api/tune", {**ask, "over": {"beep": {"volume": 5}}})["ok"]
    assert canvas.refuses(canvas.post, "/api/tune", {**ask, "state": "object:robot#flying"}) == 404
    assert canvas.refuses(canvas.post, "/api/tune", {**ask, "over": {"beep": 5}}) == 400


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


def test_one_version_is_thrown_away(canvas):
    robot = canvas.assets()["robot/robot"]
    assert canvas.post("/api/throw-away", {"asset": robot["id"], "item": robot["items"][0]["id"]})["ok"]
    assert [i["name"] for i in canvas.assets()["robot/robot"]["items"]] == ["robot-s2"]


def test_an_asset_is_deleted_once_nothing_uses_it(canvas, game):
    game.write(".assetcraft/objects/robot.md", SLIDING)
    beep = {"asset": canvas.assets()["robot/beep"]["id"]}
    assert canvas.post("/api/would-delete", beep)["uses"] == ["object:robot#sliding"] and not canvas.post("/api/delete", beep)["ok"]
    game.replace(".assetcraft/objects/robot.md", "      - {shows: object:robot#beep, after: 100}\n", "")
    said = canvas.post("/api/would-delete", beep)
    assert not said["uses"] and "beep.mp3" in said["goes"][0] and game.states()["robot/beep"] == "draft"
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


def test_a_piece_is_added_to_a_state_and_undone(edited, written):
    pieces = [{"shows": "object:robot#slide"}, {"shows": "object:robot#beep", "after": "slide.there"}, {"shows": "object:robot#beep", "after": 100}]
    did = edited.post("/api/edit", {"do": "change", "what": "object:robot#sliding", "says": {"pieces": pieces}})
    assert did["ok"] and written.read(OBJECT) == ROBOT_MD.replace("as it stops\n", "as it stops\n      - {shows: object:robot#beep, after: 100}\n")
    assert edited.post("/api/undo", {"undo": did["undo"]})["ok"] and written.read(OBJECT) == ROBOT_MD
    assert not edited.post("/api/undo", {"undo": did["undo"]})["ok"], "only once"


def test_what_somebody_else_changed_since_is_not_undone(edited, written):
    did = edited.post("/api/edit", {"do": "new", "what": "object:robot#humming", "says": {"pieces": [{"shows": "object:robot#robot"}]}, "at": 1})
    assert did["ok"] and written.read(OBJECT).index("humming") < written.read(OBJECT).index("How it is")
    written.replace(OBJECT, "It slides", "It rolls")
    assert "changed since" in edited.post("/api/undo", {"undo": did["undo"]})["said"] and "It rolls" in written.read(OBJECT)


def test_a_state_gets_another_id_in_the_scenes_too_and_that_is_undone(edited, written):
    did = edited.post("/api/edit", {"do": "rename", "what": "object:robot#sliding", "to": "object:robot#gliding"})
    assert did["ok"] and "play: gliding" in written.read(SCENE) and "id: gliding" in written.read(OBJECT)
    assert edited.post("/api/undo", {"undo": did["undo"]})["ok"] and (written.read(OBJECT), written.read(SCENE)) == (ROBOT_MD, STREET)


def test_a_state_that_a_scene_plays_stays_and_it_says_where_that_is(edited, written):
    found = edited.post("/api/would-delete", {"what": "object:robot#sliding"})
    assert found["scenes"] == [{"scene": "scene:street", "name": "The street", "start": False, "steps": [1]}]
    assert "in step 1" in edited.post("/api/edit", {"do": "delete", "what": "object:robot#sliding"})["said"] and written.read(OBJECT) == ROBOT_MD


def test_an_object_is_started_shown_and_deleted(edited, written):
    did = edited.post("/api/edit", {"do": "new", "what": "object:lamp", "says": {"name": "Lamp", "description": "It glows."}})
    assert did["ok"] and [o["name"] for o in json.loads(edited.get("/api/game"))["objects"]] == ["Lamp", "Robot"]
    found = edited.post("/api/would-delete", {"what": "object:lamp"})
    assert found["goes"][0] == "its doc, .assetcraft/objects/lamp.md" and not found["uses"] and not found["scenes"]
    assert edited.post("/api/delete", {"what": "object:lamp"})["ok"] and not (written.root / ".assetcraft/objects/lamp.md").exists()


def test_a_scene_is_deleted_and_that_is_undone(edited, written):
    did = edited.post("/api/edit", {"do": "delete", "what": "scene:street"})
    assert did["ok"] and not (written.root / SCENE).exists()
    assert edited.post("/api/undo", {"undo": did["undo"]})["ok"] and written.read(SCENE) == STREET


def scene_there(canvas, id):
    return next(s for s in json.loads(canvas.get("/api/game"))["scenes"] if s["id"] == id)


def test_a_scene_is_started_with_nothing_in_it_and_then_gets_an_object_and_a_step(edited, written):
    says = {"name": "The yard", "description": "Where it slides.", "size": [320, 180], "objects": []}
    assert edited.post("/api/edit", {"do": "new", "what": "scene:yard", "says": says})["ok"]
    assert scene_there(edited, "yard")["doc"] == {"size": [320, 180], "objects": []}
    more = {"objects": [{"shows": "object:robot"}], "script": [{"robot": {"play": "sliding"}}]}
    assert edited.post("/api/edit", {"do": "change", "what": "scene:yard", "says": more})["ok"]
    [step] = scene_there(edited, "yard")["newest"]["script"]["parts"]
    assert step["acts"][0]["who"] == "robot" and scene_there(edited, "yard")["doc"]["script"] == more["script"]


def test_a_step_is_changed_and_undone_and_the_rest_of_the_file_stays(edited, written):
    script = scene_there(edited, "street")["doc"]["script"]
    did = edited.post("/api/edit", {"do": "change", "what": "scene:street", "says": {"script": [*script, {"wait": 700}]}})
    lines = set(written.read(SCENE).splitlines()) - set(STREET.splitlines())
    assert did["ok"] and lines == {"  - wait: 700"} and set(STREET.splitlines()) <= set(written.read(SCENE).splitlines())
    assert edited.post("/api/undo", {"undo": did["undo"]})["ok"] and written.read(SCENE) == STREET


def test_the_sound_balance_is_changed_and_undone(edited, written):
    did = edited.post("/api/edit", {"do": "balance", "volumes": {"robot/beep": 0.45}})
    assert did["ok"] and edited.assets()["robot/beep"]["volume"] == 0.45
    assert edited.post("/api/undo", {"undo": did["undo"]})["ok"] and written.read(OBJECT) == ROBOT_MD
    assert edited.assets()["robot/beep"]["volume"] == 1
    assert "no sound called" in edited.post("/api/edit", {"do": "balance", "volumes": {"robot/slide": 0.5}})["said"]


def test_a_scene_that_is_not_right_has_no_doc_to_change(edited, written):
    written.replace(SCENE, "size: ", "size: 5 # ")
    assert scene_there(edited, "street")["doc"] is None


def test_an_object_that_a_scene_shows_is_not_deleted(edited, written):
    assert edited.post("/api/would-delete", {"what": "object:robot"})["scenes"][0]["start"]
    assert "used by scene:street" in edited.post("/api/delete", {"what": "object:robot"})["said"] and written.read(OBJECT) == ROBOT_MD


@pytest.mark.parametrize("body", [
    {}, {"do": "new", "what": "../x", "says": {}}, {"do": "change", "what": "object:robot"}, {"do": "delete", "what": "object:robot"},
    {"do": "rename", "what": "object:robot"}, {"do": "new", "what": "object:x", "says": {}, "at": "1"},
    {"do": "balance"}, {"do": "balance", "volumes": {}}, {"do": "balance", "volumes": {"robot/beep": "0.5"}}, {"do": "balance", "volumes": {"--yes": 1}},
])
def test_only_what_makes_sense_is_edited(edited, body):
    assert edited.refuses(edited.post, "/api/edit", body) == 400


# ---------------------------------------------------------------- links to it


def stop(canvas):
    canvas.process.terminate()
    canvas.process.wait(10)


def test_a_link_goes_to_anything_there_is_on_the_running_canvas(edited, written):
    whats = "robot robot/slide object:robot#sliding scene:street .assetcraft/drafts/robot/robot-s2.png"
    links = [line.split(": ")[-1] for line in written.run(f"link {whats}").splitlines()]
    assert links == [f"{edited.url}/#{to}" for to in ("robot", "robot/slide", "robot/sliding", "scene:street", "robot/robot@robot-s2")]
    assert written.run("link").strip() == f"{edited.url}/"


def test_a_link_to_the_review_is_of_what_has_one(edited, written):
    assert [written.run(f"link --review {what}").split()[-1] for what in ("", "robot", "scene:street")] == \
        [f"{edited.url}/#{to}" for to in ("review", "review:robot", "review:scene:street")]
    assert "a review is of an object" in written.refuses("link --review robot/slide")


def test_looking_at_something_ends_with_the_link_for_the_user(canvas, game):
    assert game.run("look robot/slide").splitlines()[-1] == f"for the user, on the canvas: {canvas.url}/#robot/slide"


def test_there_is_no_link_and_nothing_starts_while_the_canvas_is_not_running(game):
    for line in ("link robot/slide", "look robot/slide"):
        said = game.run(line)
        assert "http" not in said and "isn't running" in said and "assetcraft canvas --show robot/slide" in said
    assert not game.kept_here("canvas").with_suffix(".port").exists()


def test_there_is_no_link_once_it_is_stopped(canvas, game):
    stop(canvas)
    assert "isn't running" in game.run("link robot/slide")


def test_what_is_not_there_gets_no_link(canvas, game):
    for what in ("robot/flying", "toad", "scene:feud", "robot.png"):
        assert "http" not in game.refuses(f"link {what}")


def test_it_has_the_same_address_the_next_time(game):
    port = str(20000 + os.getpid() % 10000)  # none that the system gives out by itself, which another test could get in between
    first = Open(game, "--port", port)
    stop(first)
    again = Open(game, "--show", "robot/slide")
    try:
        assert again.url == f"{first.url}/#robot/slide" and f":{port}" in first.url
        assert "open already" in game.run("canvas --no-open")
    finally:
        stop(again)


def test_one_that_was_never_written_down_is_found_too(game):
    opened = Open(game, "--port", "4766")
    try:
        game.kept_here("canvas").with_suffix(".port").unlink()
        assert game.run("link robot").strip() == f"robot: {opened.url}/#robot"
    finally:
        stop(opened)
