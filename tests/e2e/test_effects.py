"""pixelfx's effects, as sheets, on a sprite and in a sequence."""
import json
import re

import numpy as np
import pytest
from games import blocks, pixels, same

SIDE = 256


@pytest.fixture
def robot(game):
    blocks(((190, 120, 60), (20, 24, 44, 60)), ((60, 90, 200), (44, 30, 54, 40))).save(game.root / "robot.png")
    return game


def frames(path):
    sheet = pixels(path)
    cells = [sheet[y:y + SIDE, x:x + SIDE] for y in range(0, sheet.shape[0], SIDE) for x in range(0, sheet.shape[1], SIDE)]
    return [c for c in cells if c[..., 3].any()]


def test_a_preview_is_a_draft_that_git_leaves_out(game):
    game.run("effect preview impacts/blunt-hit --name robot/dust --fps 12")
    assert (game.draft_folder("robot") / "dust.webp").stat().st_size
    assert game.states() == {"robot/dust": "draft"} and game.changes() == ["?? .assetcraft/.gitignore"]


def test_the_sheet_that_the_canvas_plays_is_the_one_the_game_gets(game):
    game.run("effect preview impacts/blunt-hit --name robot/dust --fps 12")
    draft = pixels(game.draft_folder("robot") / "dust-sheet.webp")
    logged = json.loads(game.read(".assetcraft/drafts/robot/prompts.jsonl").splitlines()[-1])["sheet"]
    game.run("publish .assetcraft/drafts/robot/dust.webp --to art/dust.webp")
    sheet = pixels(game.root / "art/dust.webp")
    seen = draft[..., 3] > 0  # a clear pixel can have any color
    assert (draft[..., 3] == sheet[..., 3]).all() and (draft[seen] == sheet[seen]).all()
    kept = json.loads(game.read(".assetcraft/sources/robot/effect/dust/source.json"))
    assert logged["ms"] == 83 and kept["recipe"][0]["sheet"] == logged


def test_one_on_a_sprite_starts_as_the_sprite_and_takes_it_away(robot):
    robot.run("""effect sheet spawn/dissolve-burn --on robot.png -o burn.webp --fps 12 --size 256 --opts '{"light": 0}'""")
    burn, solid = frames(robot.root / "burn.webp"), np.count_nonzero(pixels(robot.root / "robot.png")[..., 3])
    assert np.count_nonzero(burn[0][..., 3]) >= solid
    assert (burn[-1][..., 3] == 255).sum() < solid / 4


def test_faded_out_it_ends_empty(game):
    game.run("effect sheet impacts/ground-slam -o cut.webp --seconds 0.7 --size 256")
    game.run("effect sheet impacts/ground-slam -o fade.webp --seconds 0.7 --fade 0.8 --size 256")
    cut, fade = frames(game.root / "cut.webp"), frames(game.root / "fade.webp")
    assert len(fade) > len(cut) and fade[-1][..., 3].sum() < cut[-1][..., 3].sum() / 10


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
        robot.said = robot.run("sequence drops.yaml")
        robot.sheet = robot.draft_folder("robot") / "drops-arm-sheet.webp"
        return robot

    def test_it_says_what_happens(self, sequence):
        assert re.search("^robot-arm.png lands in frames", sequence.said, re.M) and re.search("^it ends empty", sequence.said, re.M)
        assert "CUT OFF" not in sequence.said

    def test_it_starts_as_the_whole_sprite(self, sequence):
        side = int(re.search(r"frames of (\d+)x", sequence.said)[1])
        x, y = map(int, re.search(r"frame is at (-?\d+),(-?\d+)", sequence.said).groups())
        first, robot = pixels(sequence.sheet)[:side, :side][y:y + 64, x:x + 64], pixels(sequence.root / "robot.png")
        solid = robot[..., 3] > 0  # a clear pixel can have any color
        assert ((first[..., 3] > 0) == solid).all() and (first[solid] == robot[solid]).all()

    def test_made_again_it_is_the_same(self, sequence):
        before = sequence.sheet.rename(sequence.root / "before.webp")
        sequence.run("sequence drops.yaml")
        assert same(before, sequence.sheet)
