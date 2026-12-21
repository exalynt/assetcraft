"""Overlays on a still picture and on a sheet of damage, whose frames can be of any size."""
import json

import pytest
from games import blocks, pixels
from PIL import Image

HULL = blocks(((143, 155, 176), (10, 10, 90, 40)), size=(100, 50))
FLAG = blocks(((200, 30, 30), (0, 0, 6, 20)), size=(6, 20))


@pytest.fixture
def dock(game):
    """A ship of 100x50, with a hull, and a flag to put on it."""
    HULL.save(game.root / "hull.png")
    FLAG.save(game.root / "flag.png")
    game.run("add hull.png --name ship/hull")
    return game


def test_an_item_can_stick_out_of_it(dock):
    said = dock.run("overlay ship/flag --on hull --attach flag.png --at 20,12")
    assert "1 frame of 114x64" in said and "100x50 is in the middle, 7 pixels in" in said
    sheet = pixels(dock.draft_folder("ship") / "hull-flag-sheet.webp")
    solid = sheet[..., 3] > 0
    assert solid.any(1).argmax() == 0 and solid.any(1).sum() == 20, "its bottom is on the spot, 12 + 7 down"
    assert solid[19].any() and not solid[20].any() and solid.sum() == 6 * 20
    assert dock.states() == {"ship/hull": "draft", "ship/flag": "draft"}


def test_a_picture_of_a_standard_size_keeps_to_those(dock):
    blocks(((143, 155, 176), (8, 12, 56, 60))).save(dock.root / "crate.png")
    dock.run("add crate.png --name crate/crate")
    assert "1 frame of 96x96" in dock.run("overlay crate/flag --on crate --attach flag.png --at 20,12")


def test_what_is_painted_stays_inside_and_has_versions(dock):
    for n, color in enumerate(((0, 200, 120), (200, 0, 120)), 1):
        blocks((color, (20, 20, 30, 30)), size=(100, 50)).save(dock.root / f"mark{n}.png")
    dock.run("overlay ship/mark --on hull --paint mark1.png mark2.png")
    sheet = pixels(dock.draft_folder("ship") / "hull-mark-sheet.webp")
    assert sheet.shape == (100, 100, 4)
    assert sheet[25, 25, :3].tolist() == [0, 200, 120] and sheet[75, 25, :3].tolist() == [200, 0, 120]


def test_it_is_on_every_stage_of_damage(dock):
    dock.run("damage hull.png --name ship/damaged")
    dock.run("overlay ship/gun --on damaged --point 88,25")
    dock.run("overlay ship/flag --on damaged --attach flag.png --at 20,30")
    points = json.loads((dock.draft_folder("ship") / "ship-gun.json").read_text())["damaged"]
    assert len(points) == 9 and {(p["x"], p["y"]) for p in points} == {(88, 25)} and points[0]["seen"]
    dock.run("publish ship/damaged")
    dock.run("publish ship/flag --to art/{asset}.webp")
    sheet = json.loads(dock.run("show ship/flag --json --published"))[0]["files"][0]
    assert sheet["on"] == "damaged" and sheet["file"] == "art/damaged-flag.webp"
    assert (sheet["sheet"]["width"], sheet["sheet"]["height"], len(sheet["sheet"]["frames"])) == (100, 50, 9)


def test_a_spot_beside_the_picture_is_fine_and_outside_its_frame_is_not(dock):
    dock.run("overlay ship/gun --on hull --point 95,25")
    assert json.loads((dock.draft_folder("ship") / "ship-gun.json").read_text()) == {"hull": [{"x": 95, "y": 25, "turn": 0, "seen": True}]}
    assert "isn't in ship/hull, which is 100x50" in dock.refuses("overlay ship/gun --on hull --point 100,25")


def test_the_manifest_has_the_versions_and_the_spots(dock):
    dock.run("init Dock")
    dock.replace(".assetcraft/project.md", r"^---\n\Z|^---$(?=\n(?!assetcraft))", "export: art/{object}/{asset}\nmanifest: src/assets.json\n---")
    for n in (1, 2):
        blocks(((n * 90, 200, 120), (20, 20, 30, 30)), size=(100, 50)).save(dock.root / f"mark{n}.png")
    dock.run("overlay ship/mark --on hull --paint mark1.png mark2.png")
    dock.run("overlay ship/gun --on hull --point 88,25")
    for asset in ("hull", "mark", "gun"):
        dock.run(f"publish ship/{asset}")
    assets = json.loads(dock.read("src/assets.json"))["assets"]
    assert assets["ship/mark"]["on"]["hull"]["versions"] == [0, 1]
    assert assets["ship/mark"]["on"]["hull"]["file"] == "../art/ship/hull-mark.webp"
    assert assets["ship/gun"]["points"] == "../art/ship/gun.json"


def test_what_git_has_makes_the_same_again(dock, tmp_path):
    dock.run("overlay ship/flag --on hull --attach flag.png --at 20,12")
    dock.run("publish ship/hull")
    dock.run("publish ship/flag")
    dock.commit()
    there = dock.elsewhere(tmp_path / "elsewhere")
    assert "being worked on again" in there.run("overlay ship/flag --at 20,12")
    there.run("publish ship/flag")
    assert not there.changes(".assetcraft/published")


def test_when_the_picture_changes_it_has_to_be_made_again(dock):
    dock.run("overlay ship/flag --on hull --attach flag.png --at 20,12")
    dock.run("publish ship/hull")
    dock.run("publish ship/flag")
    blocks(((43, 155, 176), (10, 5, 90, 40)), size=(100, 50)).save(dock.root / "hull.png")
    dock.run("add hull.png --name ship/hull")
    assert "for hull as it was before: flag" in dock.run("publish ship/hull")
    dock.run("overlay ship")
    assert "published/ship/hull-flag.webp" in dock.run("publish ship/flag")
    dock.run("overlay ship/flag --at 30,12")
    HULL.save(dock.root / "hull.png")
    dock.run("add hull.png --name ship/hull")
    assert "was made before hull last changed" in dock.refuses("publish ship/flag")


def test_it_can_be_moved_to_another_picture_and_taken_away(dock):
    dock.run("add hull.png --name ship/wreck")
    dock.run("overlay ship/flag --on hull --attach flag.png --at 20,12")
    dock.run("overlay ship/flag --on wreck")
    assert [f for f in dock.drafts() if "flag" in f] == ["ship/wreck-flag-sheet.webp", "ship/wreck-flag.webp"]
    dock.run("overlay ship/flag --remove")
    assert not [f for f in dock.drafts() if "flag" in f]


def test_an_object_can_have_both_kinds(dock):
    body = blocks(((190, 120, 60), (18, 26, 38, 58)))
    dock.take("ship/sail", [body] * 3)
    blocks(((0, 200, 120), (24, 38, 29, 43))).save(dock.root / "badge.png")
    dock.run("overlay ship/badge --paint badge.png")
    dock.run("overlay ship/flag --on hull --attach flag.png --at 20,12")
    dock.run("overlay ship")
    assert {f for f in dock.drafts() if "sheet" in f} >= {"ship/sail-badge-sheet.webp", "ship/hull-flag-sheet.webp"}
    assert "is an animation" in dock.refuses("overlay ship/hat --on sail --attach flag.png --at 20,12")


SCENE = """---
assetcraft: scene
id: port
name: Port
description: A ship with its flag up.
size: [160, 90]
objects:
  - {{shows: object:ship#hull, at: [80, 80], wears: {{flag: 1}}}}
{script}---
"""


def test_a_scene_shows_it_and_something_can_follow_a_spot(dock):
    dock.run("overlay ship/flag --on hull --attach flag.png --at 20,12")
    dock.run("overlay ship/gun --on hull --point 88,25")
    blocks(((250, 250, 30), (0, 0, 4, 4)), size=(4, 4)).save(dock.root / "spark.png")
    dock.run("add spark.png --name ship/spark --type effect")
    dock.write(".assetcraft/scenes/port.md", SCENE.format(script=""))
    red = (dock.moment("port")[..., :3] == (200, 30, 30)).all(-1)
    # The hull's frame is from 30,30 to 130,80, so the flag ends at 30 + 20 and 30 + 12.
    assert red[23:43, 47:53].all() and red.sum() == 6 * 20
    dock.write(".assetcraft/scenes/port.md", SCENE.format(
        script="script:\n  - add: {shows: 'object:ship#spark', follows: ship.gun, ms: 400}\n"))
    yellow = (dock.moment("port", 100)[..., :3] == (250, 250, 30)).all(-1)
    assert yellow[53:57, 116:120].all() and yellow.sum() == 16, "its middle is on the spot, at 30 + 88 and 30 + 25"


def test_without_a_name_it_gives_the_picture_to_draw_on(dock):
    dock.run("overlay ship --on hull")
    assert Image.open(dock.kept_here("overlays") / "ship" / "start-hull.png").size == (100, 50)


@pytest.mark.parametrize("line, says", [
    ("overlay ship/flag --attach flag.png --at 20,12", "For a still picture, say which with --on"),
    ("overlay ship/flag --on mast --attach flag.png --at 20,12", "There's no still picture ship/mast"),
    ("overlay ship/flag --on hull", "There's no overlay ship/flag yet"),
    ("overlay ship/flag --on hull --paint flag.png", "Paint over start-hull.png, which is 100x50"),
    ("overlay ship --on hull --attach flag.png --at 20,12", "Give the overlay a name"),
])
def test_what_it_cant_do_it_says(dock, line, says):
    assert says in dock.refuses(line)
    assert [f for f in dock.drafts()] == ["ship/hull.png", "ship/prompts.jsonl"]
