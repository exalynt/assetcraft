"""Which frames of a clip are kept, and for how long."""
import numpy as np
import pytest

from assetcraft.animation import timing


def clip(*places):
    """A block that's at these places, one for each frame."""
    frames = np.zeros((len(places), 32, 32, 4), "uint8")
    for frame, x in zip(frames, places):
        frame[10:20, x:x + 6] = 255
    return frames


def test_a_plan_as_the_user_writes_it():
    assert timing.parse_plan("0:2, 3,9:9", 10) == [[0, 2], [3, 3], [9, 9]]


@pytest.mark.parametrize("text", ["10:2", "a", "1:", "1-3", ""])
def test_a_plan_that_is_not_one_is_refused(text):
    with pytest.raises(SystemExit, match="with frames from 0 to 9"):
        timing.parse_plan(text, 10)


@pytest.mark.parametrize("frame, tick", [(0, 0), (2, 3), (3, 3), (5, 7)])
def test_the_moment_of_a_frame_is_that_of_the_next_one_kept(frame, tick):
    assert timing.moment([[0, 3], [3, 4], [5, 2]], frame) == tick


def test_a_frame_after_the_last_one_kept_has_no_moment():
    with pytest.raises(SystemExit, match="over before frame 6"):
        timing.moment([[0, 3], [5, 2]], 6)


def test_drawings_go_where_the_movement_is():
    kept = timing.spread(np.array([0, 0, 0, 0, 10, 20, 30, 30]), 0, 7, 4)
    assert kept[0] == 0 and kept[-1] == 7 and {4, 5} <= set(kept)


def test_a_loop_closes_on_itself():
    s = {"kind": "loop", "drawings": 6}
    plan = timing.auto_plan(s, clip(*[10 + round(5 * np.sin(2 * np.pi * i / 16)) for i in range(40)]))
    each = [f for f, _ in plan]
    assert len(plan) == 6 and (each[1] - each[0]) * 6 % 16 in (14, 15, 16, 0, 1, 2)
