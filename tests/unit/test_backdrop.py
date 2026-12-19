"""A picture made to repeat sideways."""
import numpy as np

from assetcraft.pictures import backdrop


def test_the_seam_takes_the_cheapest_way_down():
    cost = np.ones((4, 5))
    cost[range(4), [1, 2, 2, 3]] = 0
    assert backdrop.seam(cost).tolist() == [1, 2, 2, 3]


def test_hills_whose_ends_do_not_meet_do_after():
    y, x = np.mgrid[:544, :1152]
    tops = 300 + 60 * np.sin(x / 130) + x / 40
    hills = np.where((y > tops)[..., None], [30, 90, 40], [220, 20, 160]).astype("uint8")
    assert abs(tops[0, 0] - tops[0, -1]) > 20
    out, _ = backdrop.repeated(hills)
    line = (out[..., 1] == 90).argmax(0).astype(int)
    assert out.shape == (544, 960, 3)
    assert abs(line[0] - line[-1]) <= 8
