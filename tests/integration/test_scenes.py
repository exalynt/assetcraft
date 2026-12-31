"""A game's scenes, from their docs to what's shown of them."""
import json

import pytest
from games import ROBOT, Game, slides
from PIL import Image

DUEL = """---
assetcraft: scene
id: duel
name: The duel
description: Two robots, and one slides.
size: [160, 90]
objects:
  - {shows: object:robot#slide, at: [40, 80]}  # ours
  - id: other
    shows: object:robot#slide
    at: [120, 80]
    flip: true
script:
  - robot: {play: slide}
    other: {play: slide, after: robot.there}
---
It ends badly.
"""
ROBOT_DOC = """---
assetcraft: object
id: robot
name: Robot
description: It slides.
assets:
  - {id: slide, type: animation, cues: {there: 2}}
---
"""


@pytest.fixture
def duel(game: Game):
    ROBOT.save(game.root / "sprite.png")
    game.take("robot/slide", slides(ROBOT, 4, right=2))
    game.run("animate retime robot/slide --speed 1")
    game.write(".assetcraft/objects/robot.md", ROBOT_DOC)
    game.write(".assetcraft/scenes/duel.md", DUEL)
    return game


STATES = """states:
  - id: waiting
    pieces:
      - {shows: object:robot#slide}
  - id: sliding
    description: It slides and beeps.
    pieces:
      - {shows: object:robot#slide}
      - {shows: object:robot#beep, after: slide.there, volume: 0.5}
"""


@pytest.fixture
def stated(duel):
    """The same, where the robot has two states, and the scene uses them."""
    duel.replace(".assetcraft/objects/robot.md", "cues: {there: 2}}\n", "cues: {there: 2}}\n  - {id: beep, type: sfx}\n" + STATES)
    duel.replace(".assetcraft/scenes/duel.md", "object:robot#slide, at", "object:robot, at")
    duel.replace(".assetcraft/scenes/duel.md", "robot: {play: slide}", "robot: {play: sliding}")
    return duel


# docqet:verifies capability:put-together-state
def test_show_says_what_a_state_is_put_together_from(stated):
    assert "scene:duel" in stated.run("show robot/sliding")
    assert "scene:duel" in stated.run("show object:robot#waiting"), "as what the robot is in when nothing else is said"
    assert [p["shows"] for p in json.loads(stated.run("show robot/sliding --json"))["pieces"]] == ["object:robot#slide", "object:robot#beep"]


def test_an_objects_states_are_listed_with_it(stated):
    assert "waiting, sliding" in stated.run("list") and "sliding" not in stated.run("list --type sfx")
    assert "It slides and beeps." in stated.run("show robot") and "robot/waiting" in stated.run("show scene:duel")


# docqet:verifies capability:line-up-state rule:doc-change-keeps-the-rest rule:breaking-change-refused
def test_a_states_pieces_are_moved_and_the_rest_of_the_file_stays(stated):
    path = ".assetcraft/objects/robot.md"
    before = stated.read(path)
    stated.run("scene tune robot/sliding beep.after='slide.there - 40' beep.volume=0.25 slide.cues.there=3")
    assert stated.read(path) == before.replace("after: slide.there, volume: 0.5", "after: slide.there - 40, volume: 0.25").replace("{there: 2}", "{there: 3}")
    assert json.loads(stated.run("show robot/sliding --json"))["pieces"][1]["starts"] == 239
    stated.run("validate")
    tuned = stated.read(path)
    stated.refuses("scene tune robot/sliding slide.cues.there=99")
    assert stated.read(path) == tuned, "there's no such frame, so what waits for it would never come"
    stated.run("scene tune robot/sliding beep.after= beep.volume= slide.cues.there=2 slide.cues.gone=1")
    assert stated.read(path) == before.replace(", after: slide.there, volume: 0.5", "").replace("{there: 2}", "{there: 2, gone: 1}")


def test_show_has_what_code_needs_to_build_a_state(stated):
    stated.made("robot", "beep.mp3", b"beep", kind="sfx", what="beep")
    stated.run("animate retime robot/slide --drop 1")  # so its frames in the sheet aren't numbered as they're drawn
    found = json.loads(stated.run("show robot/sliding --json"))
    slide, beep = found["pieces"]
    assert (slide["sheet"]["width"], [cell for cell, _ in slide["sheet"]["frames"]]) == (64, [0, 1, 2]) and not found["loop"]
    assert slide["cues"]["there"]["frame"] == beep["on_frame"] == 1 and slide["cues"]["there"]["ms"] == beep["starts"]
    stated.run("publish robot/slide --to art/slide.webp")
    published = json.loads(stated.run("show robot/sliding --json --published"))
    assert (published["shown"], published["pieces"][0]["file"]) == ("published", "art/slide.webp")


def test_a_state_is_previewed_by_itself(stated, tmp_path):
    stated.run(f"scene preview robot/sliding -o {tmp_path / 'look'}")
    assert sorted(p.name for p in (tmp_path / "look").iterdir()) == [f"{stated.root.name}-robot-sliding{end}" for end in ("-moments.png", ".webp")]


def test_a_renamed_object_has_its_new_name_in_its_states_and_where_it_stands(stated):
    stated.run("rename object:robot object:tin-can")
    assert "{shows: object:tin-can#beep, after: slide.there" in stated.read(".assetcraft/objects/tin-can.md")
    said = stated.read(".assetcraft/scenes/duel.md")
    assert "{shows: object:tin-can, at" in said and "- tin-can: {play: sliding}" in said
    stated.run("validate")


def test_show_says_what_is_in_it_and_what_happens_when(duel):
    said = duel.run("show scene:duel")
    assert "Two robots, and one slides." in said and "It ends badly." in said and "120,80" in said
    facts = json.loads(duel.run("show scene:duel --json"))
    assert facts["ms"] == 186 + 4 * 93 and [o["key"] for o in facts["shown"]] == ["robot", "other"]


def test_it_is_in_the_list_and_its_objects_say_so(duel):
    assert "scene:duel" in duel.run("list") and "scene:duel" in duel.run("list --type scene") and "scene:duel" not in duel.run("list --type sfx")
    assert [s["ref"] for s in json.loads(duel.run("list --json"))["scenes"]] == ["scene:duel"]
    assert "scene:duel" in duel.run("show robot")


# docqet:verifies rule:unmade-asset-is-no-mistake
def test_in_a_clone_a_draft_is_only_not_published_and_nothing_is_wrong(duel, tmp_path):
    duel.commit()
    clone = duel.elsewhere(tmp_path / "clone")
    clone.run("validate")
    assert (duel.states()["robot/slide"], clone.states()["robot/slide"]) == ("draft", "not published")
    clone.replace(".assetcraft/scenes/duel.md", "robot.there", "robot.gone")
    clone.refuses("validate")


# docqet:verifies capability:stage-scene rule:doc-change-keeps-the-rest
def test_place_writes_only_where_it_stands(duel):
    duel.run("scene place duel robot=50,82 other=-4,80")
    assert duel.read(".assetcraft/scenes/duel.md") == DUEL.replace("[40, 80]", "[50, 82]").replace("[120, 80]", "[-4, 80]")


# docqet:verifies capability:play-scene
def test_preview_draws_it_at_its_size_and_its_moments(duel, tmp_path):
    duel.run(f"scene preview duel -o {tmp_path}")
    with Image.open(next(tmp_path.glob("*-duel.webp"))) as moving:
        assert moving.size == (160, 90) and moving.n_frames > 2
    duel.run(f"scene preview duel --at 0,186 -o {tmp_path / 'other'}")
    assert [p.name for p in (tmp_path / "other").iterdir()] == [f"{duel.root.name}-duel-moments.png"]


def test_a_sequence_stands_where_its_sprite_does_also_one_from_before_that_was_written_down(duel):
    duel.write(".assetcraft/drafts/robot/ends.yaml", "name: robot/ends\nsize: 128\nthings:\n  - {sprite: robot.png, throw: {to: 60, high: 20}, until: 8}\n")
    ROBOT.save(duel.draft_folder("robot") / "robot.png")
    duel.run("sequence .assetcraft/drafts/robot/ends.yaml")
    duel.replace(".assetcraft/scenes/duel.md", "other: {play: slide, after: robot.there}", "other: {play: ends}")

    def drawn():
        duel.run(f"scene preview duel --at 0 -o {duel.root / 'look'}")
        return (duel.root / "look" / f"{duel.root.name}-duel-moments.png").read_bytes()
    before, log = drawn(), duel.draft_folder("robot") / "prompts.jsonl"
    assert '"own"' in log.read_text()
    log.write_text("".join(json.dumps({**e, "sheet": {k: v for k, v in (e.get("sheet") or {}).items() if k != "own"}} if e.get("sheet") else e) + "\n"
                           for e in map(json.loads, log.read_text().splitlines())))
    assert drawn() == before


def test_a_renamed_object_has_its_new_name_in_the_script(duel):
    duel.run("rename object:robot object:tin-can")
    said = duel.read(".assetcraft/scenes/duel.md")
    assert "shows: object:tin-can#slide" in said and "- tin-can: {play: slide}" in said and "after: tin-can.there" in said
    assert "robot." not in said and "# ours" in said
    assert not json.loads(duel.run("show scene:duel --json"))["wrong"]


def test_a_scene_is_renamed_too(duel):
    duel.run("rename scene:duel scene:last-duel")
    assert "id: last-duel" in duel.read(".assetcraft/scenes/last-duel.md")


# ---------------------------------------------------------------- what sways, turns, scrolls and shines

def test_a_piece_is_set_to_sway_and_turn_one_setting_at_a_time(stated):
    path = ".assetcraft/objects/robot.md"
    before = stated.read(path)
    stated.run("scene tune robot/sliding slide.sways.by=0,2 slide.sways.ms=2600 beep.turn=30")
    assert "shows: object:robot#slide, sways: {by: [0, 2], ms: 2600}}" in stated.read(path) and "turn: 30," in stated.read(path)
    stated.run("scene tune robot/sliding slide.sways.turn=1.5 slide.sways.by=")
    assert "sways: {ms: 2600, turn: 1.5}}" in stated.read(path)
    stated.run("validate")
    stated.run("scene tune robot/sliding slide.sways= beep.turn=")
    assert stated.read(path) == before


def test_a_scene_with_a_view_is_told_and_drawn(duel, tmp_path):
    path = ".assetcraft/scenes/duel.md"
    duel.replace(path, r"at: \[40, 80\]\}  # ours", "at: [40, 80], turn: 90, scroll: 0}")
    duel.replace(path, "    flip: true\n", "    flip: true\n    repeats: true\n")
    duel.replace(path, r"  - robot: \{play: slide\}", "  - view: {to: [60, 0], ms: 400, ease: both}\n    robot: {play: slide}")
    duel.run("validate")
    duel.run("show scene:duel")
    duel.run(f"scene preview duel --at 0,399 -o {tmp_path / 'look'}")
    assert (tmp_path / "look" / f"{duel.root.name}-duel-moments.png").is_file()


def test_show_says_that_an_asset_is_light_and_what_it_turns_around(duel):
    duel.replace(".assetcraft/objects/robot.md", "type: animation,", "type: animation, light: true, pivot: [32, 40.5],")
    said = duel.run("show robot/slide")
    assert "light" in said and "32,40.5" in said
