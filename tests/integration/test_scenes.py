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


def test_show_says_what_a_state_is_put_together_from(stated):
    said = stated.run("show robot/sliding")
    assert "object:robot#sliding, a state of Robot: It slides and beeps." in said and "after slide.there, volume 0.5" in said
    assert "186  object:robot#beep on robot" in said and "seen in: scene:duel" in said
    assert "seen in: scene:duel" in stated.run("show object:robot#waiting"), "as what the robot is in when nothing else is said"
    assert [p["shows"] for p in json.loads(stated.run("show robot/sliding --json"))["pieces"]] == ["object:robot#slide", "object:robot#beep"]


def test_an_objects_states_are_listed_with_it(stated):
    assert "its states: waiting, sliding" in stated.run("list") and "states" not in stated.run("list --type sfx")
    assert "sliding            2 pieces. It slides and beeps." in stated.run("show robot")
    assert "robot/waiting" in stated.run("show scene:duel")


@pytest.mark.parametrize("old, new, says", [
    ("slide.there", "slide.gone", "state sliding: object:robot#sliding: `after: slide.gone`: slide has no cue `gone`"),
    ("#beep, after", "#boop, after", "state sliding: there's no object:robot#boop"),
    ("id: sliding", "id: slide", "state slide has the ID of one of its assets"),
    ("id: sliding", "id: waiting", "state waiting is in it twice"),
    ("volume: 0.5", "volume: 5", "state sliding: piece 2: `volume` is from 0 to 1"),
])
def test_validate_finds_what_is_wrong_in_a_state(stated, old, new, says):
    assert "nothing wrong" in stated.run("validate")
    stated.replace(".assetcraft/objects/robot.md", old, new)
    assert says in stated.refuses("validate")


def test_a_states_pieces_are_moved_and_the_rest_of_the_file_stays(stated):
    path = ".assetcraft/objects/robot.md"
    before = stated.read(path)
    stated.run("scene tune robot/sliding beep.after='slide.there - 40' beep.volume=0.25 slide.cues.there=3")
    assert stated.read(path) == before.replace("after: slide.there, volume: 0.5", "after: slide.there - 40, volume: 0.25").replace("{there: 2}", "{there: 3}")
    assert "239  object:robot#beep on robot" in stated.run("show robot/sliding") and "nothing wrong" in stated.run("validate")
    stated.run("scene tune robot/sliding beep.after= beep.volume= slide.cues.there=2 slide.cues.gone=1")
    assert stated.read(path) == before.replace(", after: slide.there, volume: 0.5", "").replace("{there: 2}", "{there: 2, gone: 1}")


@pytest.mark.parametrize("line, says", [
    ("robot/sliding boop.volume=1", "has no piece boop. It has slide, beep"), ("robot/sliding beep.volume=5", "`volume` is from 0 to 1"),
    ("robot/sliding beep.after=slide.gone", "slide has no cue `gone`"), ("robot/sliding slide.at=1,2", "the first piece is what the others go by"),
    ("robot/sliding beep.offset=4,-2", "it follows none"), ("robot/sliding beep.offset=4", "`offset` is how far"),
    ("robot/sliding beep=1", "isn't <piece>.<setting>=<value>"), ("robot/flying beep.volume=1", "There's no state robot/flying"),
])
def test_what_would_break_a_state_is_not_written(stated, line, says):
    before = stated.read(".assetcraft/objects/robot.md")
    assert says in stated.refuses(f"scene tune {line}") and stated.read(".assetcraft/objects/robot.md") == before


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
    assert "its there: frame 1 of the sheet, counted from 0" in stated.run("show robot/slide")


def test_a_state_is_previewed_by_itself(stated, tmp_path):
    stated.run(f"scene preview robot/sliding -o {tmp_path / 'look'}")
    assert sorted(p.name for p in (tmp_path / "look").iterdir()) == [f"{stated.root.name}-robot-sliding{end}" for end in ("-moments.png", ".webp")]
    assert "There's no state robot/flying. There is: object:robot#waiting, object:robot#sliding" in stated.refuses("scene preview robot/flying")


def test_a_renamed_object_has_its_new_name_in_its_states_and_where_it_stands(stated):
    stated.run("rename object:robot object:tin-can")
    assert "{shows: object:tin-can#beep, after: slide.there" in stated.read(".assetcraft/objects/tin-can.md")
    said = stated.read(".assetcraft/scenes/duel.md")
    assert "{shows: object:tin-can, at" in said and "- tin-can: {play: sliding}" in said
    assert "nothing wrong" in stated.run("validate")


def test_show_says_what_is_in_it_and_what_happens_when(duel):
    said = duel.run("show scene:duel")
    assert "The duel: Two robots, and one slides." in said and "It ends badly." in said
    assert "at 120,80, mirrored" in said and "186  other plays slide" in said
    facts = json.loads(duel.run("show scene:duel --json"))
    assert facts["ms"] == 186 + 4 * 93 and [o["key"] for o in facts["shown"]] == ["robot", "other"]


def test_it_is_in_the_list_and_its_objects_say_so(duel):
    assert "scene:duel, The duel: 2 in it, with a script" in duel.run("list") and "scene:duel" not in duel.run("list --type sfx")
    assert [s["ref"] for s in json.loads(duel.run("list --json"))["scenes"]] == ["scene:duel"]
    assert "seen in: scene:duel" in duel.run("show robot")


def test_the_list_can_be_only_the_scenes(duel):
    assert duel.run("list --type scene") == "scene:duel, The duel: 2 in it, with a script\n"
    (duel.root / ".assetcraft/scenes/duel.md").unlink()
    assert "There's nothing like that here." in duel.run("list --type scene")


def test_two_scenes_cannot_have_one_id(duel):
    duel.write(".assetcraft/scenes/other.md", DUEL)
    assert "scene:duel is .assetcraft/scenes/duel.md already" in duel.refuses("validate")


@pytest.mark.parametrize("old, new, says", [
    ("^id: duel\n", "", "its `id` has to be lowercase words"), ("^id: duel", "id: The Duel", "its `id` has to be lowercase words"),
    ("^name: .*\n", "", "it needs a `name`"), ("^description: .*\n", "", "it needs a `description`"),
    ("size:", "big:", "needs a `size`"), ("robot.there", "robot.gone", "no cue `gone`"),
    ("object:robot#slide, at", "object:robot#hop, at", "no object:robot#hop"),
    ("^description", "look: grim\ndescription", "`look` isn't a field of a scene"),
])
def test_validate_finds_what_is_wrong_in_one(duel, old, new, says):
    assert "duel.md" not in duel.call("validate").stdout
    duel.replace(".assetcraft/scenes/duel.md", old, new)
    assert says in duel.refuses("validate")


def test_in_a_clone_a_draft_is_only_not_published_and_nothing_is_wrong(duel, tmp_path):
    duel.commit()
    clone = duel.elsewhere(tmp_path / "clone")
    assert "nothing wrong" in clone.run("validate")
    assert (duel.states()["robot/slide"], clone.states()["robot/slide"]) == ("draft", "not published")
    assert "no drafts of it on this computer" in clone.run("show robot/slide") and "this computer" not in duel.run("show robot/slide")
    clone.replace(".assetcraft/scenes/duel.md", "robot.there", "robot.gone")
    assert "no cue `gone`" in clone.refuses("validate")


def test_validate_finds_cues_that_are_not_frames(duel):
    duel.replace(".assetcraft/objects/robot.md", "there: 2", "there: soon")
    assert "`cues` has a name for each moment" in duel.refuses("validate")


def test_place_writes_only_where_it_stands(duel):
    duel.run("scene place duel robot=50,82 other=-4,80")
    assert duel.read(".assetcraft/scenes/duel.md") == DUEL.replace("[40, 80]", "[50, 82]").replace("[120, 80]", "[-4, 80]")
    assert "has no toad. It has robot, other" in duel.refuses("scene place duel toad=1,2")
    assert "isn't <object>=<x>,<y>" in duel.refuses("scene place duel robot=left")


def test_preview_draws_it_at_its_size_and_its_moments(duel, tmp_path):
    duel.run(f"scene preview duel -o {tmp_path}")
    with Image.open(next(tmp_path.glob("*-duel.webp"))) as moving:
        assert moving.size == (160, 90) and moving.n_frames > 2
    duel.run(f"scene preview duel --at 0,186 -o {tmp_path / 'other'}")
    assert [p.name for p in (tmp_path / "other").iterdir()] == [f"{duel.root.name}-duel-moments.png"]
    assert "558 ms long" in duel.refuses("scene preview duel --at 900")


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


def test_one_that_is_not_there_is_told_with_those_that_are(duel):
    for line in ("show scene:feud", "scene preview feud", "scene place feud robot=1,2", "canvas --no-open --scene feud"):
        assert "There's no scene:feud. There is: scene:duel" in duel.refuses(line)


def test_a_state_with_the_id_of_an_asset_is_told_and_nothing_breaks(stated):
    stated.replace(".assetcraft/objects/robot.md", "id: sliding", "id: slide")
    assert stated.refuses("validate").count("has the ID of one of its assets") == 1


# ---------------------------------------------------------------- what sways, turns, scrolls and shines

def test_a_piece_is_set_to_sway_and_turn_one_setting_at_a_time(stated):
    path = ".assetcraft/objects/robot.md"
    before = stated.read(path)
    stated.run("scene tune robot/sliding slide.sways.by=0,2 slide.sways.ms=2600 beep.turn=30")
    assert "shows: object:robot#slide, sways: {by: [0, 2], ms: 2600}}" in stated.read(path) and "turn: 30," in stated.read(path)
    stated.run("scene tune robot/sliding slide.sways.turn=1.5 slide.sways.by=")
    assert "sways: {ms: 2600, turn: 1.5}}" in stated.read(path) and "nothing wrong" in stated.run("validate")
    stated.run("scene tune robot/sliding slide.sways= beep.turn=")
    assert stated.read(path) == before


@pytest.mark.parametrize("line, says", [
    ("slide.sways.by=0,2", "`sways` is how far it goes to and fro"), ("slide.sways.far=2", "2 can't be its sways far"),
    ("slide.sways=2", "isn't <piece>.<setting>=<value>"), ("beep.turn=left", "left can't be its turn"),
])
def test_what_does_not_sway_is_not_written(stated, line, says):
    before = stated.read(".assetcraft/objects/robot.md")
    assert says in stated.refuses(f"scene tune robot/sliding {line}") and stated.read(".assetcraft/objects/robot.md") == before


def test_a_scene_with_a_view_is_told_and_drawn(duel, tmp_path):
    path = ".assetcraft/scenes/duel.md"
    duel.replace(path, r"at: \[40, 80\]\}  # ours", "at: [40, 80], turn: 90, scroll: 0}")
    duel.replace(path, "    flip: true\n", "    flip: true\n    repeats: true\n")
    duel.replace(path, r"  - robot: \{play: slide\}", "  - view: {to: [60, 0], ms: 400, ease: both}\n    robot: {play: slide}")
    assert "nothing wrong" in duel.run("validate")
    said = duel.run("show scene:duel")
    assert "turned 90°, stays in the picture" in said and "repeats sideways" in said and "0  the view goes to 60,0" in said
    duel.run(f"scene preview duel --at 0,399 -o {tmp_path / 'look'}")
    duel.replace(path, "ease: both", "ease: slow")
    assert "step 1, the view: `ease` is in for a slow start" in duel.refuses("validate")


@pytest.mark.parametrize("more, says", [
    ("light: 3", "`light`, whether it lights up what's behind it, is true or false"), ("pivot: 5", "`pivot` is the place in its own frame"),
    ("light: true, pivot: [32, 40.5]", None),
])
def test_validate_knows_light_and_pivots(duel, more, says):
    duel.replace(".assetcraft/objects/robot.md", "type: animation,", f"type: animation, {more},")
    if says:
        assert says in duel.refuses("validate")
    else:
        assert "nothing wrong" in duel.run("validate")
        said = duel.run("show robot/slide")
        assert "light: it's added to what's behind it" in said and "turns around: 32,40.5 in its own frame" in said
