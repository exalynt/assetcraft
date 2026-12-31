"""What each command takes, and what it refuses before it makes anything."""
import argparse
from types import SimpleNamespace

import numpy as np
import pytest
from games import blocks
from PIL import Image

from assetcraft.animation import sequence, touchup
from assetcraft.cli import animate, command, pictures, sounds
from assetcraft.cli.command import UsageError
from assetcraft.pictures import add, damage, parts, pixelate
from assetcraft.project.balance import volume_said
from assetcraft.scenes.tune import read_settings
from assetcraft.sound import like


def test_settings_of_pieces_are_read_one_by_one():
    said = ["spark.at=96,93", "kick.cues.hit=9", "pod.sways.by=0,2", "pod.sways.ms=2600", "step.after=kick.hit - 40", "step.volume="]
    assert read_settings(said) == {"spark": {"at": [96, 93]}, "kick": {"cues": {"hit": 9}}, "pod": {"sways": {"by": [0, 2], "ms": 2600}},
                                   "step": {"after": "kick.hit - 40", "volume": None}}


@pytest.mark.parametrize("setting", ["beep=1", "beep.turn=left", "beep.offset=x", "slide.sways=2", "slide.sways.far=2"])
def test_what_is_not_a_setting_is_refused(setting):
    with pytest.raises(SystemExit):
        read_settings([setting])


def test_a_sound_and_its_volume():
    assert volume_said("pond/croak=0.55") == ("pond/croak", 0.55)
    for wrong in ("pond/croak=1.5", "pond/croak"):
        with pytest.raises(ValueError):
            volume_said(wrong)


def test_places_and_frames_are_whole_numbers():
    assert command.numbers(2, "63,45")("-3,45") == [-3, 45] and animate.frame_numbers("14, 15") == {14, 15}
    wrong = ((command.numbers(2, "63,45"), "63"), (command.numbers(4, "0,0,8,8"), "a,b,c,d"), (animate.frame_numbers, "x"), (animate.frame_numbers, ""))
    for read, text in wrong:
        with pytest.raises(argparse.ArgumentTypeError):
            read(text)


@pytest.fixture
def crate(tmp_path):
    """A sequence of one thing, with settings of its own and of the thing's."""
    blocks(((120, 80, 40), (20, 40, 44, 60))).save(tmp_path / "crate.png")
    return lambda thing, **spec: sequence.Sequence(tmp_path / "s.yaml", {"things": [{"sprite": "crate.png", "until": 4} | thing], **spec})


def test_a_sequence_is_as_long_as_what_is_in_it(crate):
    assert crate({"pos": [30, [40, 42]], "throw": {"to": [30, 50], "high": 8.5}}, ms=80, seed=3).length >= 4


@pytest.mark.parametrize("thing, spec", [
    ({}, {"ms": 0}), ({}, {"ms": "fast"}), ({}, {"seed": -1}), ({}, {"frames": 4.5}), ({"until": 4.5}, {}), ({"count": "many"}, {}), ({"pos": [3]}, {}),
    ({"pos": 3}, {}), ({"throw": {"high": "up"}}, {}), ({"path": [[0, "a", 0]]}, {}), ({"drift": ["a", 0]}, {}),
], ids=str)
def test_a_sequence_with_a_setting_that_is_not_one_is_refused(crate, thing, spec):
    with pytest.raises(SystemExit):
        crate(thing, **spec)


def test_the_shape_of_a_part():
    assert parts.inside_of("lid", {"shape": [2, 2, 6, 6]}, 8, 8).sum() == 16
    for spec in ({}, {"shape": [2, 2]}, {"shape": "all"}):
        with pytest.raises(SystemExit):
            parts.inside_of("lid", spec, 8, 8)


# ---------------------------------------------------------------- pictures

SHEET = blocks(*(((250, 120, 30), (n % 3 * 40 + 10, n // 3 * 30 + 5, n % 3 * 40 + 30, n // 3 * 30 + 25)) for n in range(5)), size=(120, 60))


def cut(**more):
    return add.facts_of(SimpleNamespace(**{"picture": "boom.webp", "frame": (40, 30), "frames": None, "ms": [67], "loop": False, "origin": None} | more), SHEET)


def test_a_sheet_has_as_many_frames_as_there_is_something_in():
    assert cut(origin=(20, 25)) == {"w": 40, "h": 30, "frames": 5, "ms": 67, "loop": False, "origin": [20, 25], "own": [0, 0, 40, 30]}


@pytest.mark.parametrize("more", [{"frame": (41, 30)}, {"frames": 7}, {"ms": None}, {"ms": [67, 67]}, {"origin": (40, 5)}],
                         ids=["frames that don't fit", "too many", "no times", "too few times", "an origin outside"])
def test_a_sheet_that_cannot_be_cut_like_that_is_refused(more):
    with pytest.raises(SystemExit):
        cut(**more)


@pytest.fixture
def pictures_here(tmp_path):
    blocks(((143, 155, 176), (0, 0, 8, 8)), size=(16, 16)).save(tmp_path / "small.png")
    Image.new("RGBA", (64, 64), "#8f9bb080").save(tmp_path / "soft.png")
    frames = [Image.new("RGBA", (16, 16), c) for c in ("red", "blue")]
    frames[0].save(tmp_path / "moving.webp", save_all=True, append_images=frames[1:], duration=50, lossless=True)
    (tmp_path / "boom.gif").touch()
    return tmp_path


NOT_TAKEN = {
    "another kind of file": ("boom.gif", {}),
    "no picture": ("nothing.png", {}),
    "one that moves": ("moving.webp", {}),
    "times without frames": ("small.png", {"ms": [67]}),
    "an origin that's no effect's": ("small.png", {"origin": (4, 5)}),
}


@pytest.mark.parametrize("name, more", NOT_TAKEN.values(), ids=NOT_TAKEN)
def test_a_picture_that_cannot_be_taken_in_is_refused(pictures_here, name, more):
    none = dict.fromkeys(("frame", "frames", "ms", "loop", "origin", "type"))
    with pytest.raises(SystemExit):
        add.add(SimpleNamespace(picture=pictures_here / name, name="effects/boom", **none | more))


@pytest.mark.parametrize("name", ["nothing.png", "small.png", "soft.png"])
def test_what_damage_would_not_show_on_is_refused(pictures_here, name):
    with pytest.raises(SystemExit):
        damage.sprite_from(pictures_here / name)


def test_pixelate_only_makes_a_picture_smaller():
    with pytest.raises(SystemExit):
        pixelate.gridded((np.zeros((64, 64, 3)), np.ones((64, 64)), np.ones((64, 64), bool)), 0.5, None)


@pytest.mark.parametrize("crop", ["0,0,512", "0,0,0,420", "-1,0,512,420", "0,0,512,x"], ids=["three numbers", "no width", "outside", "not a number"])
def test_a_crop_that_is_no_box_is_refused(crop):
    with pytest.raises(argparse.ArgumentTypeError):
        pictures.box(crop)


def test_a_crop_past_the_picture_is_refused(tmp_path):
    Image.new("RGB", (512, 512)).save(tmp_path / "large.png")
    assert pixelate.cut(tmp_path / "large.png", None, 40, (0, 0, 512, 512))[1].shape == (512, 512)
    with pytest.raises(SystemExit):
        pixelate.cut(tmp_path / "large.png", None, 40, (1, 0, 512, 512))


def test_a_change_to_a_picture_of_another_size_is_refused(tmp_path):
    for name, side in (("before", 32), ("now", 16)):
        Image.new("RGB", (side, side)).save(tmp_path / f"{name}.png")
    finished = SimpleNamespace(finished=np.zeros((4, 4, 4), "uint8"), settings={}, before=tmp_path / "before.png")
    with pytest.raises(SystemExit):
        pixelate.pixelate_onto(SimpleNamespace(input=[str(tmp_path / "now.png")], output=str(tmp_path / "out.png")), finished)


class TestTouchUp:
    """What's brought back of an animation of two drawings."""

    def back(self, folder, page, out=True):
        np.save(folder / "drawings.npy", np.zeros((2, 64, 64, 4), "uint8"))
        page.save(folder / "touchup.png")
        touchup.bring_back(folder, {"size": 64} | ({"touching": {"order": [0, 1], "file": "touchup.png"}} if out else {}))

    @pytest.mark.parametrize("page, out", [(Image.new("RGBA", (256, 128)), True), (Image.new("RGBA", (128, 64), "#ff00005a"), True),
                                           (Image.new("RGBA", (128, 64)), False)], ids=["another size", "half clear", "nothing was handed out"])
    def test_what_cannot_be_taken_back_is_refused(self, tmp_path, page, out):
        with pytest.raises(SystemExit):
            self.back(tmp_path, page, out)

    def test_one_that_is_out_to_aseprite_is_not_taken_back_without_it(self, tmp_path, monkeypatch):
        monkeypatch.setattr(touchup.aseprite, "find", lambda: None)
        np.save(tmp_path / "drawings.npy", np.zeros((2, 64, 64, 4), "uint8"))
        with pytest.raises(SystemExit):
            touchup.bring_back(tmp_path, {"size": 64, "touching": [0, 1]})


# ---------------------------------------------------------------- options that don't go together

@pytest.mark.parametrize("more", [{"size": 64}, {"width": 320}, {"palette": "#ffffff"}, {"crop": (0, 0, 512, 420)}])
def test_a_change_to_a_published_picture_has_its_settings_already(more):
    with pytest.raises(UsageError):
        pictures.pixelate(["a.png"], "b.png", like="robot/robot", **more)


@pytest.mark.parametrize("more", [{}, {"like": "robot/step", "duration": 3}], ids=["nothing to go by", "a length of its own"])
def test_a_sound_effect_has_words_or_a_sound_to_start_from(more):
    with pytest.raises(UsageError):
        sounds.sfx("robot/step-2", **more)


def test_what_is_not_a_sound_has_no_variations(tmp_path):
    (tmp_path / "step.png").touch()
    for wrong in (tmp_path / "step.png", tmp_path / "gone.mp3"):
        with pytest.raises(SystemExit):
            like.original(str(wrong))
