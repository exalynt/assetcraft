"""`assetcraft left`: what's between how things are and a finished set."""
import json

import pytest
from games import ROBOT, Game, blocks, slides

DOC = """---
assetcraft: object
id: robot
name: Robot
description: It slides.
assets:
  - {id: robot, type: sprite}
  - {id: slide, type: animation}
  - {id: dirt, type: animation}
  - {id: beep, type: sfx, description: A short beep.}
states:
  - {id: sliding, pieces: [{shows: object:robot#slide}]}
---
"""


@pytest.fixture
def robot(game: Game):
    """A robot with two sprites to pick from, an animation with dirt on it, and no sound yet."""
    game.run('init "Robots"')
    ROBOT.save(game.root / "sprite.png")
    blocks(((200, 0, 0), (20, 34, 30, 44))).save(game.root / "dirt.png")
    for seed in (1, 2):
        game.made("robot", f"robot-s{seed}.png", (game.root / "sprite.png").read_bytes(), kind="image", what="robot", text="a robot", seed=seed)
    game.take("robot/slide", slides(ROBOT, 4, right=2))
    game.run("animate retime robot/slide --speed 1")
    game.run("overlay robot/dirt --paint dirt.png")
    game.write(".assetcraft/objects/robot.md", DOC)
    return game


def left(game, what=""):
    return json.loads(game.run(f"left {what} --json"))


def names(those):
    return [x["name"] for x in those]


def test_it_has_what_there_is_nothing_of_what_to_pick_and_what_is_ready(robot):
    found = left(robot, "robot")
    assert (names(found["nothing"]), names(found["pick"]), names(found["ready"])) == (["robot/beep"], ["robot/robot"], ["robot/slide", "robot/dirt"])
    told = robot.run("left")
    assert "robot/beep, sfx: A short beep." in told and "assetcraft look robot/robot" in told and "assetcraft publish robot --ready" in told


def test_a_state_has_only_what_it_shows(robot):
    found = left(robot, "robot/sliding")
    assert names(found["ready"]) == ["robot/slide"] and not found["nothing"] and not found["pick"]
    assert "no state robot/flying" in robot.refuses("left robot/flying")


def test_an_overlay_is_out_of_date_once_its_animation_is_changed(robot):
    assert not left(robot)["outdated"]
    robot.run("animate retime robot/slide --drop 3")
    assert left(robot)["outdated"] == [{"object": "robot", "names": ["robot/dirt"]}]
    robot.run("overlay robot")
    assert not left(robot)["outdated"]


def test_nothing_is_left_once_all_of_it_is_published_and_copied(robot):
    robot.run("publish robot/sliding --ready")
    assert "Nothing is left to do for object:robot#sliding" in robot.run("left robot/sliding")
    robot.replace(".assetcraft/project.md", "^# export: .*", "export: art/{object}/{asset}")
    assert left(robot, "robot/sliding")["copies"] == [{"name": "robot/slide", "file": "art/robot/slide.webp", "how": "missing"}]
    robot.run("export")
    assert left(robot, "robot/sliding")["done"]


def test_a_scene_that_cannot_be_played_still_says_what_is_left_in_it(robot):
    robot.write(".assetcraft/scenes/street.md", "---\nassetcraft: scene\nid: street\nname: Street\ndescription: It slides.\nsize: [160, 90]\nobjects:\n"
                "  - {shows: object:robot#slide, at: [40, 80]}\n  - {shows: object:robot#gone, at: [80, 80]}\n---\n")
    found = left(robot, "scene:street")
    assert any("gone" in w["says"] for w in found["wrong"]) and "robot/slide" in names(found["ready"])


def test_it_changes_nothing(robot):
    robot.commit()
    before = robot.drafts()
    robot.run("left")
    assert robot.drafts() == before and not robot.changes()
