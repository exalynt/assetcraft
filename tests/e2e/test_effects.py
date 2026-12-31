"""pixelfx's effects, as sheets, on a sprite and in a sequence."""
import json

import pytest
from games import blocks, pixels, same


@pytest.fixture
def robot(game):
    blocks(((190, 120, 60), (20, 24, 44, 60)), ((60, 90, 200), (44, 30, 54, 40))).save(game.root / "robot.png")
    return game


def test_a_preview_is_a_draft_that_git_leaves_out(game):
    game.run("effect preview impacts/blunt-hit --name robot/dust --fps 12")
    assert (game.draft_folder("robot") / "dust.webp").stat().st_size
    assert game.states() == {"robot/dust": "draft"} and game.changes() == ["?? .assetcraft/.gitignore"]


# docqet:verifies capability:use-ready-made-effect
def test_the_sheet_that_the_canvas_plays_is_the_one_the_game_gets(game):
    game.run("effect preview impacts/blunt-hit --name robot/dust --fps 12")
    draft = pixels(game.draft_folder("robot") / "dust-sheet.webp")
    logged = json.loads(game.read(".assetcraft/drafts/robot/prompts.jsonl").splitlines()[-1])["sheet"]
    game.run("publish .assetcraft/drafts/robot/dust.webp --to art/dust.webp")
    sheet = pixels(game.root / "art/dust.webp")
    seen = draft[..., 3] > 0  # a clear pixel can have any color
    assert (draft[..., 3] == sheet[..., 3]).all() and (draft[seen] == sheet[seen]).all()
    kept = game.record("robot/dust", "effect")
    assert logged["ms"] == 83 and kept["recipe"][0]["sheet"] == logged


# docqet:verifies rule:hand-changes-not-lost
def test_a_sheet_is_never_written_over_a_file_of_the_users(game):
    mine = game.write("dust.webp", "mine")
    game.refuses("effect sheet impacts/blunt-hit -o dust.webp")
    assert mine.read_text() == "mine"
    game.run("effect sheet impacts/blunt-hit -o dust.webp --replace")
    game.run("effect sheet impacts/blunt-hit -o dust.webp --fps 12")


class TestSequence:
    @pytest.fixture
    def sequence(self, robot):
        """A robot drops its arm, which lands, and falls to dust."""
        robot.write("robot.yaml", "{image: robot.png, parts: {arm: {shape: [44, 30, 54, 40]}}}\n")
        robot.run("parts cut robot.yaml")
        robot.write("drops.yaml", """name: robot/drops-arm
things:
  - {sprite: robot-rest.png, until: 30, then: {effect: spawn/dissolve-burn, opts: {light: 0}}}
  - {sprite: robot-arm.png, until: 4}
  - {sprite: robot-arm.png, at: 4, until: 34, fade: 6, throw: {to: 70, high: 10, spin: 3}, lands: impacts/blunt-hit}
  - {chips: robot.png, count: 5, at: [4, 8], until: 20, throw: {to: [0, 64], high: [4, 20]}}
""")
        robot.run("sequence drops.yaml")
        robot.sheet = robot.draft_folder("robot") / "drops-arm-sheet.webp"
        return robot

    # docqet:verifies rule:same-request-same-art
    def test_made_again_it_is_the_same(self, sequence):
        before = sequence.sheet.rename(sequence.root / "before.webp")
        sequence.run("sequence drops.yaml")
        assert same(before, sequence.sheet)
