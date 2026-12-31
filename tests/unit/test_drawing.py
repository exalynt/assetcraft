"""Drawing in code: what's put, turned, stretched and recolored keeps to the picture's own pixels."""
import numpy as np
import pytest

from assetcraft.pictures import drawing as d

PIECE = d.rows("""
#oo.
#oxo
""", {"#": "#101010", "o": "#808080", "x": "#ff0000"})


def colors(picture):
    return {tuple(c) for c in d.pixels(picture).reshape(-1, 4) if c[3]}


def test_a_quarter_turn_is_the_picture_turned_to_the_pixel():
    turned, _ = d.turned(PIECE, 90, (2, 1))
    left, top, right, bottom = d.box(turned)
    assert (d.pixels(turned)[top:bottom, left:right] == np.rot90(d.pixels(PIECE), -1)).all()
    frame = d.put(d.blank(10, 10), PIECE, 3, 3, turn=90, pivot=(2, 1))
    assert d.box(frame) == (4, 2, 6, 6), "about the point of the piece at 5,4 on the frame"


# docqet:verifies rule:finished-art-is-true-pixels
def test_any_turn_has_only_the_colors_it_had():
    big = d.image(np.kron(d.pixels(PIECE), np.ones((4, 4, 1), "uint8")))
    for turn in (15, 22.5, 45, 200):
        turned, _ = d.turned(big, turn)
        assert colors(turned) <= colors(big)
        assert abs(int((d.pixels(turned)[..., 3] > 0).sum()) - 7 * 16) <= 16


def test_a_band_is_repeated_or_taken_out():
    taller = d.pixels(d.stretch(PIECE, rows=(0, 1), by=2))
    assert taller.shape[:2] == (4, 4) and (taller[0] == taller[1]).all() and (taller[3] == d.pixels(PIECE)[1]).all()
    assert d.stretch(PIECE, cols=(1, 3), by=-1).size == (3, 2)
    with pytest.raises(SystemExit):
        d.stretch(PIECE, cols=(1, 3), by=-3)


def test_colors_change_only_where_they_are_asked_to():
    blue = d.recolor(PIECE, {"#808080": "#5a9de0"})
    assert colors(blue) == {(16, 16, 16, 255), (90, 157, 224, 255), (255, 0, 0, 255)}
    lit = d.ramp(PIECE, ["#000000", "#444444", "#ffffff"], among=["#808080", "#ff0000"])
    assert d.hexed(d.pixels(lit)[0, 0]) == "#101010", "what it isn't among stays"
    assert {d.hexed(c) for c in d.pixels(lit)[0, 1:3]} == {"#ffffff"}


def test_an_outline_is_just_outside_and_a_seat_on_the_edge():
    lined = d.pixels(d.outline(PIECE, "#000000", grow=True))
    assert lined.shape[:2] == (4, 6) and d.hexed(lined[0, 1]) == "#000000" and d.hexed(lined[0, 0]) != "#000000", "and not round the corners"
    seated = d.pixels(d.seat(PIECE, size=(8, 8), middle=True))
    assert seated[7, ..., 3].any() and not seated[5, ..., 3].any() and seated[..., 3].nonzero()[1].min() == 2


def test_a_drawing_has_a_color_for_every_character():
    with pytest.raises(SystemExit):
        d.rows("#?", {"#": "#101010"})


def test_a_layer_is_what_changed():
    hurt = d.put(PIECE.copy(), d.rows("x", {"x": "#00ff00"}), 3, 0)
    layer = d.pixels(d.changed(PIECE, hurt))
    assert layer[..., 3].sum() == 255 and d.hexed(layer[0, 3]) == "#00ff00"
