"""`assetcraft look`: one picture of what an agent is working on."""
import re

import numpy as np
import pytest
from games import ROBOT, Game, pixels, slides

from assetcraft.sound.samples import write

DOC = """---
assetcraft: object
id: robot
name: Robot
description: It slides.
assets:
  - {id: robot, type: sprite}
  - {id: slide, type: animation, cues: {stop: 3}}
  - {id: clang, type: sfx}
states:
  - {id: sliding, pieces: [{shows: object:robot#slide}, {shows: object:robot#clang, after: slide.stop}]}
---
"""


@pytest.fixture
def robot(game: Game):
    """A robot that's published as it slides, with a slower one that's being tried, and a sound that's loudest after 100 ms."""
    ROBOT.save(game.root / "sprite.png")
    game.take("robot/slide", slides(ROBOT, 4, right=2))
    game.run("animate retime robot/slide --speed 1")
    game.write(".assetcraft/objects/robot.md", DOC)
    game.run("publish robot/slide")
    game.run("animate retime robot/slide --speed 0.5")
    sound = np.zeros((22050, 1))
    sound[4410:8820, 0] = np.sin(np.arange(4410) / 5) * np.linspace(0.5, 0, 4410)
    write(game.root / "clang.mp3", sound, 44100)
    game.made("robot", "clang.mp3", (game.root / "clang.mp3").read_bytes(), kind="sfx", what="clang", text="a clang")
    return game


def looked(game, line):
    """What it says, and the picture that it made."""
    said = game.run(f"look {line}")
    return said, pixels(re.search(r"look at: (.+?\.png)", said)[1])


# docqet:verifies capability:look-closely
def test_an_asset_has_the_published_one_and_the_draft_enlarged(robot):
    said, page = looked(robot, "robot/slide")
    assert (page[..., :3] == (190, 120, 60)).all(2).sum() > 8 * 20 * 32  # both, four frames each, several times as large
    assert page.shape[1] > 400


def test_only_what_is_published_is_the_same_whatever_is_being_tried(robot):
    _, before = looked(robot, "robot/slide --published")
    robot.run("animate retime robot/slide --drop 3")
    assert np.array_equal(looked(robot, "robot/slide --published")[1], before)


def test_one_frame_is_by_its_number(robot):
    assert looked(robot, "robot/slide --frame 3 --mark 20,30")[1].size


# docqet:verifies capability:check-sound-timing
def test_a_state_says_when_its_sound_is_really_heard(robot):
    said, _ = looked(robot, "robot/sliding")
    assert "assetcraft scene tune robot/sliding clang.after='slide.stop - " in said


def test_what_it_suggests_has_the_sound_loudest_right_then(robot):
    said, _ = looked(robot, "robot/sliding")
    robot.run(re.search(r"assetcraft (scene tune .+)", said)[1])
    assert "scene tune" not in looked(robot, "robot/sliding")[0]


# docqet:verifies capability:check-sound-timing
def test_a_sound_too_slow_for_its_cue_is_cut_and_then_loudest_right_then(robot):
    robot.write(".assetcraft/objects/robot.md", DOC.replace("stop: 3", "stop: 0"))
    said, _ = looked(robot, "robot/sliding")
    for line in re.findall(r"assetcraft ((?:cut|scene tune) .+)", said):
        robot.run(line)
    said, _ = looked(robot, "robot/sliding")
    assert "assetcraft cut" not in said and "scene tune" not in said


def test_a_sound_and_a_whole_object_are_a_picture_too(robot):
    assert "loudest" in looked(robot, "robot/clang")[0]
    assert looked(robot, "robot")[1].size
