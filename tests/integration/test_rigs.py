"""A rig with bones, among an object's drafts: its movements and looks are drafts, and it's kept with them."""
import json

import pytest

from assetcraft.pictures import drawing as d

ART = d.rows("""
..########..
..#oooooo#..
..#o#oo#o#..
..#oooooo#..
..########..
....#oo#....
....#oo#....
....#oo#....
...######...
...#yyyy#...
...######...
""", {"#": "#14182a", "o": "#b8c2dc", "y": "#f0a63c"})

RIG = """image: claw.png
frame: [24, 24]
place: [6, 2]
bones:
  leg: {at: [6, 5], stretches: {rows: [6, 7]}}
  foot: {at: [6, 8], follows: leg}
parts:
  foot: {shape: [3, 8, 9, 11]}
  leg: {shape: [4, 5, 8, 8]}
  body: {shape: [2, 0, 10, 5]}
looks:
  hurt: claw-hurt.png
spots:
  tip: {at: [6, 11], follows: foot}
motions:
  reach:
    keys:
      - {ms: 100, tween: 1}
      - {ms: 200, leg: {stretch: 4}, foot: 90}
"""


@pytest.fixture
def claw(game):
    folder = game.draft_folder("claw")
    folder.mkdir(parents=True)
    ART.save(folder / "claw.png")
    d.put(ART.copy(), d.rows("rr", {"r": "#a8521e"}), 4, 2).save(folder / "claw-hurt.png")
    game.write(".assetcraft/drafts/claw/rig.yaml", RIG)
    return game


# docqet:verifies capability:move-parts-of-picture
def test_its_movements_and_looks_are_drafts_timed_by_their_keys(claw):
    claw.run("draw claw/rig.yaml")
    assert claw.states() == {"claw/reach": "draft", "claw/reach-hurt": "draft", "claw/claw": "draft", "claw/claw-hurt": "draft"}
    entry = [json.loads(line) for line in claw.read(".assetcraft/drafts/claw/prompts.jsonl").splitlines()][-2]
    assert entry["sheet"]["ms"] == [100, 100, 200], "a frame in between, with its key's time"
    tip = entry["spots"]["tip"]
    assert tip[0] == [12.0, 13.0, 0.0] and tip[-1] == [9.0, 14.0, 90.0], "4 lower with the leg, and a quarter turn round the foot"
    sheet = d.pixels(claw.draft_folder("claw") / "reach-sheet.png")
    still = sheet[:, :24]
    assert (still[2:13, 6:18] == d.pixels(ART)).all(), "standing still, it's the picture, at its place in the frame"
    assert (sheet[..., 3] > 0)[:, 48:].sum() > (still[..., 3] > 0).sum(), "the leg is longer"


def test_it_draws_the_same_again_from_what_git_has(claw, tmp_path):
    claw.run("draw claw/rig.yaml")
    claw.run("publish claw/reach")
    claw.run("publish claw/reach-hurt")
    claw.commit()
    there = claw.elsewhere(tmp_path / "elsewhere")
    there.run("draw claw/reach")
    assert there.read(".assetcraft/drafts/claw/rig.yaml") == RIG and (there.draft_folder("claw") / "claw-hurt.png").is_file()
    assert there.states() == {"claw/reach": "published", "claw/reach-hurt": "published"}, "and nothing is new"


def test_a_key_moves_only_bones_there_are(claw):
    claw.replace(".assetcraft/drafts/claw/rig.yaml", "foot: 90", "toe: 90")
    claw.refuses("draw claw/rig.yaml")
    claw.replace(".assetcraft/drafts/claw/rig.yaml", "toe: 90", "foot: {stretch: 2}")
    claw.refuses("draw claw/rig.yaml")
    assert claw.drafts() == ["claw/claw-hurt.png", "claw/claw.png", "claw/rig.yaml"]
