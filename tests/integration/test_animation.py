"""An animation after Wan: touched up by hand, and with art that goes along. The takes are made here, since there's no GPU."""
import json

import numpy as np
import pytest
from games import blocks, pixels, slides
from PIL import Image

SHEET = ".assetcraft/drafts/painted/wave-sheet.webp"


class TestOverlays:
    @pytest.fixture
    def robot(self, game):
        """A block with a face that moves right by 2 pixels in each frame."""
        body = blocks(((20, 20, 30), (16, 24, 40, 60)), ((190, 120, 60), (18, 26, 38, 58)), ((240, 240, 90), (21, 30, 25, 34)),
                      ((60, 90, 200), (30, 44, 36, 54)))
        game.take("robot/slide", slides(body, 6, right=2))
        return game

    @pytest.mark.parametrize("what, art, line", [
        ("badge", blocks(((0, 200, 120), (24, 38, 29, 43))), "--paint art.png"),
        ("hat", blocks(((200, 30, 30), (0, 0, 8, 6)), size=(8, 6)), "--attach art.png --at 28,26"),
    ], ids=["painted on", "attached"])
    def test_art_goes_along(self, robot, what, art, line):
        art.save(robot.root / "art.png")
        robot.run(f"overlay robot/{what} {line}")
        sheet = pixels(robot.draft_folder("robot") / f"slide-{what}-sheet.webp")
        left = [int(sheet[:, i * 64:i * 64 + 64, 3].any(0).argmax()) for i in range(6)]
        assert left == pytest.approx([24 + 2 * i for i in range(6)], abs=1)

    def test_a_point_is_followed(self, robot):
        robot.run("overlay robot/spark --point 33,49")
        path = json.loads((robot.draft_folder("robot") / "robot-spark.json").read_text())["slide"]
        assert all(p["seen"] for p in path)
        assert [p["x"] for p in path] == pytest.approx([33 + 2 * i for i in range(6)], abs=1)

    def test_one_is_thrown_away_without_the_others(self, robot):
        blocks(((0, 200, 120), (24, 38, 29, 43))).save(robot.root / "badge.png")
        robot.run("overlay robot/badge --paint badge.png")
        robot.run("overlay robot/spark --point 33,49")
        robot.run("clean robot/spark --yes")
        assert not (robot.draft_folder("robot") / "robot-spark.json").exists()
        assert (robot.draft_folder("robot") / "slide-badge-sheet.webp").exists()


class TestTouchUpWithoutAseprite:
    @pytest.fixture
    def painted(self, game):
        take = game.take("painted/wave", slides(blocks(((190, 120, 60), (18, 26, 38, 58))), 4, right=2), plan=[[0, 3], [2, 5], [3, 3]])
        game.page = take / "touchup.png"
        return game

    def paint(self, game, *dots):
        page = Image.open(game.page).convert("RGBA")
        for at, color in dots:
            page.putpixel(at, color)
        page.save(game.page)

    def test_what_is_painted_goes_in_the_animation(self, painted):
        painted.run("animate touchup painted/wave")
        self.paint(painted, ((64 + 30, 40), (255, 0, 0, 255)))
        painted.run("animate touchup painted/wave --done")
        assert pixels(painted.root / SHEET)[40, 64 + 30].tolist() == [255, 0, 0, 255]

def test_a_picture_is_made_of_its_parts(game):
    blocks(((190, 120, 60), (20, 24, 44, 60)), ((60, 90, 200), (44, 30, 54, 40))).save(game.root / "robot.png")
    game.write("robot.yaml", "{image: robot.png, parts: {arm: {shape: [44, 30, 54, 40]}}}\n")
    game.run("parts cut robot.yaml")
    robot, arm, rest = (pixels(game.root / name) for name in ("robot.png", "robot-arm.png", "robot-rest.png"))
    assert (arm + rest == robot).all() and np.count_nonzero(arm[..., 3]) == 100
