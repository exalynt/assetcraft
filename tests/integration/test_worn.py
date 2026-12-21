"""An overlay in a scene, while the animation that it's on is being changed."""
import json

import pytest
from games import ROBOT, Game, blocks, slides

DOC = """---
assetcraft: object
id: robot
name: Robot
description: It slides.
assets:
  - {id: slide, type: animation}
  - {id: dirt, type: animation}
---
"""
SCENE = """---
assetcraft: scene
id: street
name: The street
description: It slides by, all dirty.
size: [160, 90]
objects:
  - {shows: object:robot#slide, at: [40, 80], wears: {dirt: 2}}
script:
  - robot: {play: slide}
---
"""


@pytest.fixture
def dirty(game: Game):
    """A robot whose slide is published with its dirt, and is then being tried with fewer drawings."""
    ROBOT.save(game.root / "sprite.png")
    for n, color in enumerate(((200, 0, 0), (0, 0, 200)), 1):
        blocks((color, (20, 34, 30, 44))).save(game.root / f"dirt-{n}.png")
    game.take("robot/slide", slides(ROBOT, 4, right=2))
    game.run("animate retime robot/slide --speed 1")
    game.run("overlay robot/dirt --paint dirt-1.png dirt-2.png")
    game.write(".assetcraft/objects/robot.md", DOC)
    game.write(".assetcraft/scenes/street.md", SCENE)
    for name in ("slide", "dirt"):
        game.run(f"publish robot/{name}")
    game.run("animate retime robot/slide --drop 3")
    return game


def test_a_scene_still_plays_while_an_animation_has_other_drawings_than_its_overlay(dirty):
    said = dirty.run("scene preview street --at 0")
    assert "object:robot#dirt was made for slide with other drawings" in said and "Run: assetcraft overlay robot" in said


def test_what_is_published_is_shown_as_it_was(dirty):
    assert "note:" not in dirty.run("scene preview street --at 0 --published")
    [dirt] = json.loads(dirty.run("show robot/dirt --json"))
    assert [f["sheet"]["frames"] for f in dirt["files"]] == [[[n, 93] for n in range(4)]]


def test_it_is_worn_again_once_it_is_made_again(dirty):
    dirty.run("overlay robot")
    assert "note:" not in dirty.run("scene preview street --at 0")
    assert (dirty.moment("street") == (0, 0, 200, 255)).all(2).any()
