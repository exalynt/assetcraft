"""Stages of damage for a still sprite."""
import numpy as np
import pytest
from PIL import Image, ImageDraw

from assetcraft.pictures import damage


@pytest.fixture(scope="module")
def crate():
    picture = Image.new("RGBA", (64, 64))
    ImageDraw.Draw(picture).rectangle((8, 12, 55, 59), "#8f9bb0", "#1b1d2a")
    return np.asarray(picture)


CRACKED = {"cracks": ("#ffffff", "#2f7fd0")}


def damaged(sprite, seed=1, **look):
    return damage.Damaged(sprite, damage.Look(**look), seed)


def solid(frame):
    return int((frame[..., 3] > 0).sum())


@pytest.mark.parametrize("look", [{}, CRACKED, {"marks": True}], ids=["holes", "cracks", "marks"])
def test_it_starts_whole_and_each_stage_is_another(crate, look):
    stages = damaged(crate, **look).stages()
    assert len(stages) == len(damage.STAGES)
    assert (stages[0] == crate).all()
    assert all((a != b).any() for a, b in zip(stages, stages[1:]))
    assert {a for s in stages for a in np.unique(s[..., 3])} == {0, 255}, "every pixel stays solid or empty"


@pytest.mark.parametrize("marks", [False, True])
def test_what_breaks_loses_pieces_and_what_is_only_marked_keeps_its_shape(crate, marks):
    stages = damaged(crate, marks=marks).stages()
    assert (solid(stages[-1]) == solid(crate)) == marks


def test_it_has_the_colors_that_are_asked_for(crate):
    stages = np.array(damaged(crate, glow=("#00ff00", "#008800"), **CRACKED).stages())
    colors = {tuple(map(int, p)) for p in stages[..., :3].reshape(-1, 3)}
    assert {(0, 255, 0), (0, 136, 0), (255, 255, 255), (47, 127, 208)} <= colors


def test_the_spots_are_on_the_sprite_and_apart(crate):
    spots = damaged(crate).spots
    assert all(crate[int(y), int(x), 3] for x, y in spots)
    assert min(np.hypot(*(a - b)) for n, a in enumerate(spots) for b in spots[:n]) > 4


# docqet:verifies rule:same-request-same-art
def test_a_seed_is_the_same_every_time_and_another_is_not(crate):
    first, again, other = (damaged(crate, seed=seed).stages()[-1] for seed in (1, 1, 2))
    assert (first == again).all()
    assert (first != other).any()


def test_a_wide_sheet_goes_on_in_another_row():
    frames = [np.full((10, 30, 4), n + 1, np.uint8) for n in range(5)]
    sheet = damage.rows_of(frames, 70)
    assert sheet.shape == (30, 60, 4)
    assert [int(sheet[y, x, 0]) for y in (0, 10, 20) for x in (0, 30)] == [1, 2, 3, 4, 5, 0]
