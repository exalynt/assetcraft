"""Buttons, panels and layers, each from one finished picture."""
import json
import re

import numpy as np
import pytest
from games import pixels
from PIL import Image, ImageDraw


class TestUi:
    @pytest.fixture
    def menu(self, game):
        button = Image.new("RGBA", (64, 64))
        draw = ImageDraw.Draw(button)
        draw.rounded_rectangle((4, 20, 59, 45), 4, "#c08050", "#180c08")
        draw.line((8, 21, 55, 21), "#ffe0b0")
        draw.line((8, 43, 55, 43), "#603020")
        button.save(game.root / "button.png")
        return game

    # docqet:verifies capability:make-button-states
    def test_a_button_has_its_states_side_by_side(self, menu):
        facts = json.loads(re.search(r"button\.webp (\{.*\})", menu.run("ui button button.png --name menu/button"))[1])
        assert facts["drawn"] == [56, 26]
        assert pixels(menu.draft_folder("menu") / "button.webp").shape == (facts["h"], facts["w"] * 4, 4)
        first = (menu.draft_folder("menu") / "button.webp").read_bytes()
        menu.run("ui button button.png --name menu/button --press 5")
        menu.run("ui button button.png --name menu/button")
        assert (menu.draft_folder("menu") / "button.webp").read_bytes() == first
        assert [f for f in menu.drafts() if f.endswith(".webp")] == ["menu/button-2.webp", "menu/button.webp"], "another one is beside it, and the same isn't"
        menu.refuses("ui button button.png --name menu/deep --press 26 --whole")

    # docqet:verifies capability:make-stretching-panel
    @pytest.mark.parametrize("line", ["button button.png --name menu/it --whole", "panel button.png --name menu/it"])
    def test_the_others_are_made_too(self, menu, line):
        menu.run(f"ui {line}")
        assert menu.states() == {"menu/it": "draft"}

    def test_a_preview_is_only_to_look_at(self, menu):
        """Publishing a shine's moving preview would delete its sheet."""
        menu.run("ui shine button.png --name menu/shine --size 90x30 --corners 9,9,5,5")
        assert json.loads(menu.read(".assetcraft/drafts/menu/prompts.jsonl").splitlines()[0])["corners"] == [9, 9, 5, 5]
        before = menu.drafts()
        menu.refuses("publish .assetcraft/drafts/menu/shine.webp --to art/shine.webp")
        assert menu.drafts() == before
        assert menu.states() == {"menu/shine": "draft"}


# docqet:verifies capability:make-scrolling-background
def test_hills_become_a_layer_that_repeats(game):
    """Drawn on magenta, as FLUX does it, with ends that don't meet."""
    y, x = np.mgrid[:544, :1152]
    hills = np.where((y > 300 + 60 * np.sin(x / 130) + x / 40)[..., None], [30, 90, 40], [220, 20, 160])
    Image.fromarray(hills.astype("uint8")).save(game.root / "hills.png")
    drawn = (game.root / "hills.png").read_bytes()
    game.refuses("backdrop repeat hills.png -o hills.png")
    assert (game.root / "hills.png").read_bytes() == drawn
    game.run("backdrop repeat hills.png -o repeat.png")
    game.run("backdrop repeat hills.png -o repeat.png")
    game.run("pixelate repeat.png -o far.png -w 320")
    game.run("pixelate repeat.png -o near.png -w 320 --transparent auto")
    near = pixels(game.root / "near.png")
    solid = near[..., 3] > 0
    tops = solid.argmax(0).astype(int)
    assert near.shape == (180, 320, 4) and 0 < solid.mean() < 0.6
    assert abs(np.diff(np.append(tops, tops[0]))).max() <= 4, "there's a step where it repeats"
    game.run("backdrop scroll far.png:0.2 near.png:1:20 --name menu/layers --seconds 1")
    assert (game.draft_folder("menu") / "layers.webp").is_file()


@pytest.fixture
def bust(game):
    """A large picture of a body on green, which fades into a pale band at the bottom."""
    picture = Image.new("RGB", (512, 512), (90, 170, 90))
    picture.paste((150, 60, 40), (180, 100, 330, 512))
    picture.paste((235, 235, 225), (0, 440, 512, 512))
    picture.save(game.root / "bust.png")
    return game


# docqet:verifies capability:turn-into-pixel-art
def test_a_crop_through_the_subject_seats_it_on_the_bottom_edge(bust):
    bust.run("pixelate bust.png -o bust-64.png --size 64 --transparent auto --crop 0,0,512,420")
    solid = pixels(bust.root / "bust-64.png")[..., 3] > 0
    assert solid[-1].any() and solid.any(1).sum() == 60, "it fills the frame but for the margin at the top"


# docqet:verifies rule:changed-picture-is-another-version
def test_pixelate_writes_over_no_large_picture(bust):
    """Not the one it reads, nor another, which the steps after it would then be made from."""
    for n in (1, 2):
        bust.made("robot", f"idea-s{n}.png", (bust.root / "bust.png").read_bytes(), kind="image", what="idea")
    drafts = ".assetcraft/drafts/robot"
    before = bust.drafts()
    bust.refuses(f"pixelate {drafts}/idea-s1.png {drafts}/idea-s2.png -o {drafts}/idea.png --size 64 --transparent auto --each")
    bust.refuses(f"pixelate {drafts}/idea-s1.png -o {drafts}/idea-s2.png --size 64 --transparent auto")
    bust.refuses("pixelate bust.png -o bust.png --size 64 --transparent auto")
    large = (bust.root / "bust.png").read_bytes()
    assert bust.drafts() == before and all((bust.root / drafts / f"idea-s{n}.png").read_bytes() == large for n in (1, 2))
    bust.run(f"pixelate {drafts}/idea-s1.png {drafts}/idea-s2.png -o {drafts}/robot.png --size 64 --transparent auto --each")
    assert {"robot/robot-s1.png", "robot/robot-s2.png"} <= set(bust.drafts())
