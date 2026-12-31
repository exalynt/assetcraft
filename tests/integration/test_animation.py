"""An animation after Wan: touched up by hand, and with art that goes along. The takes are made here, since there's no GPU."""
import json

import numpy as np
import pytest
from games import ROBOT, blocks, pixels, slides
from PIL import Image
from stand_ins import Animator

SHEET = ".assetcraft/drafts/painted/wave-sheet.webp"


# docqet:verifies capability:animate-sprite rule:animation-keeps-its-sprite
def test_a_sprite_becomes_an_animation_in_its_own_colors(game):
    ROBOT.save(game.root / "robot.png")
    with Animator() as wan:
        game.run("animate make robot.png --name robot/slide --kind loop --size 64 --character 'a robot' --does 'slides'", {"COMFYUI_URL": wan.address})
    assert game.states() == {"robot/slide": "draft"}
    sheet = pixels(game.draft_folder("robot") / "slide-sheet.webp")
    first, last = sheet[:, :64], sheet[:, -64:]
    assert {tuple(c) for c in sheet.reshape(-1, 4)} == {tuple(c) for c in np.asarray(ROBOT).reshape(-1, 4)}, "nothing mixed, and nothing half clear"
    left = [int(f[..., 3].any(0).argmax()) for f in (first, last)]
    assert left[0] < left[1] and (first[..., 3].any(1) == last[..., 3].any(1)).all(), "it goes along, on the same line"


class TestOverlays:
    @pytest.fixture
    def robot(self, game):
        """A block with a face that moves right by 2 pixels in each frame."""
        body = blocks(((20, 20, 30), (16, 24, 40, 60)), ((190, 120, 60), (18, 26, 38, 58)), ((240, 240, 90), (21, 30, 25, 34)),
                      ((60, 90, 200), (30, 44, 36, 54)))
        game.take("robot/slide", slides(body, 6, right=2))
        return game

    # docqet:verifies capability:put-art-on-character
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

    def test_art_that_was_refused_is_never_used(self, robot):
        blocks(((200, 30, 30), (0, 0, 8, 6)), size=(8, 6)).save(robot.root / "hat.png")
        robot.refuses("overlay robot/hat --attach hat.png --at 0,0")
        robot.refuses("overlay robot/hat --attach cap.png --at 28,26")
        robot.refuses("overlay robot/slide --attach hat.png --at 28,26")
        assert not robot.drafts()
        robot.run("overlay robot/hat --attach hat.png --at 28,26")
        (robot.root / "hat.png").unlink()
        robot.run("overlay robot/hat --at 30,26")

    # docqet:verifies capability:follow-spot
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

    # docqet:verifies capability:touch-up-animation
    def test_what_is_painted_goes_in_the_animation(self, painted):
        painted.run("animate touchup painted/wave")
        self.paint(painted, ((64 + 30, 40), (255, 0, 0, 255)))
        painted.run("animate touchup painted/wave --done")
        assert pixels(painted.root / SHEET)[40, 64 + 30].tolist() == [255, 0, 0, 255]

    # docqet:verifies rule:hand-changes-not-lost
    def test_what_was_not_taken_back_stays(self, painted):
        painted.run("animate touchup painted/wave")
        self.paint(painted, ((30, 40), (255, 0, 0, 255)))
        painted.refuses("animate touchup painted/wave")
        painted.run("animate touchup painted/wave --done")
        assert pixels(painted.root / SHEET)[40, 30].tolist() == [255, 0, 0, 255]
        painted.run("animate touchup painted/wave")

    # docqet:verifies rule:hand-changes-not-lost
    def test_a_sheet_is_never_written_over_a_file_of_the_users(self, painted):
        mine = painted.write("wave.webp", "mine")
        painted.refuses("animate sheet painted/wave -o wave.webp")
        assert mine.read_text() == "mine"
        painted.commit()
        painted.run("animate sheet painted/wave -o wave.webp")
        painted.run("animate retime painted/wave --drop 3")
        painted.run("animate sheet painted/wave -o wave.webp")
        assert pixels(mine).shape == (64, 128, 4), "its own is written again"


def test_a_picture_is_made_of_its_parts(game):
    blocks(((190, 120, 60), (20, 24, 44, 60)), ((60, 90, 200), (44, 30, 54, 40))).save(game.root / "robot.png")
    game.write("robot.yaml", "{image: robot.png, parts: {arm: {shape: [44, 30, 54, 40]}}}\n")
    game.run("parts cut robot.yaml")
    robot, arm, rest = (pixels(game.root / name) for name in ("robot.png", "robot-arm.png", "robot-rest.png"))
    assert (arm + rest == robot).all() and np.count_nonzero(arm[..., 3]) == 100
    game.run("parts cut robot.yaml")
    blocks(((1, 2, 3), (0, 0, 4, 4))).save(game.root / "robot-arm.png")
    game.refuses("parts cut robot.yaml")
    assert pixels(game.root / "robot-arm.png")[0, 0].tolist() == [1, 2, 3, 255], "changed since, so it stays"
