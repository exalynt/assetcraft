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

    def test_a_button_has_its_states_side_by_side(self, menu):
        facts = json.loads(re.search(r"button\.webp (\{.*\})", menu.run("ui button button.png --name menu/button"))[1])
        assert facts["drawn"] == [56, 26]
        assert pixels(menu.draft_folder("menu") / "button.webp").shape == (facts["h"], facts["w"] * 4, 4)

    @pytest.mark.parametrize("line", ["button button.png --name menu/it --whole", "panel button.png --name menu/it"])
    def test_the_others_are_made_too(self, menu, line):
        menu.run(f"ui {line}")
        assert menu.states() == {"menu/it": "draft"}

    def test_a_preview_is_only_to_look_at(self, menu):
        """Publishing a shine's moving preview would delete its sheet."""
        menu.run("ui shine button.png --name menu/shine --size 90x30")
        before = menu.drafts()
        assert "only to look at" in menu.refuses("publish .assetcraft/drafts/menu/shine.webp --to art/shine.webp")
        assert menu.drafts() == before
        assert re.search("shine +ui +draft +being worked on", menu.run("list"))


def test_hills_become_a_layer_that_repeats(game):
    """Drawn on magenta, as FLUX does it, with ends that don't meet."""
    y, x = np.mgrid[:544, :1152]
    hills = np.where((y > 300 + 60 * np.sin(x / 130) + x / 40)[..., None], [30, 90, 40], [220, 20, 160])
    Image.fromarray(hills.astype("uint8")).save(game.root / "hills.png")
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


def test_a_sprite_isnt_made_larger_by_pixelate(game):
    sprite = Image.new("RGBA", (64, 64))
    ImageDraw.Draw(sprite).rectangle((24, 24, 40, 60), fill="#3060c0")
    sprite.save(game.root / "small.png")

    assert "only makes a picture smaller" in game.refuses("pixelate small.png -o large.png --size 128")
