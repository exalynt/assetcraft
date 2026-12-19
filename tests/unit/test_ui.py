"""What stretches of a drawing, and a button's states."""
import numpy as np
import pytest
from PIL import Image, ImageDraw

from assetcraft.pictures import ui


@pytest.fixture(scope="module")
def drawn():
    button = Image.new("RGBA", (56, 26))
    draw = ImageDraw.Draw(button)
    draw.rounded_rectangle((0, 0, 55, 25), 4, "#c08050", "#180c08")
    draw.line((4, 1, 51, 1), "#ffe0b0")
    draw.line((4, 23, 51, 23), "#603020")
    return np.asarray(button)


@pytest.fixture(scope="module")
def small(drawn):
    return ui.stretchable(drawn, None)


def test_stretched_to_the_size_it_was_drawn_at_it_is_the_drawing_again(drawn, small):
    piece, corners = small
    assert piece.shape[0] < drawn.shape[0] and piece.shape[1] < drawn.shape[1]
    assert (ui.stretched(piece, corners, 56, 26) == drawn).all()


def test_stretched_it_has_no_color_of_its_own(drawn, small):
    big = ui.stretched(*small, 200, 90)
    assert big.shape == (90, 200, 4)
    assert {tuple(p) for p in big.reshape(-1, 4)} <= {tuple(p) for p in drawn.reshape(-1, 4)}


def test_smaller_than_its_corners_is_refused(small):
    with pytest.raises(SystemExit, match="too small"):
        ui.stretched(*small, 3, 3)


def test_corners_that_leave_nothing_between_them_are_refused(drawn):
    with pytest.raises(SystemExit, match="leave nothing"):
        ui.stretchable(drawn, (28, 28, 4, 4))


def test_the_states_of_a_button(drawn):
    normal, hover, pressed, disabled = ui.states(drawn, 12, 2)
    outline = (0, 28)
    assert hover[..., :3].sum() > normal[..., :3].sum()
    assert (hover[outline] == normal[outline]).all(), "the darkest lines stay as they are"
    assert all((s[..., 3] == normal[..., 3]).all() for s in (hover, disabled))
    assert not pressed[:2, :, 3].any() and pressed[-1, 28, 3] == 255, "its top goes down and its bottom stays"
