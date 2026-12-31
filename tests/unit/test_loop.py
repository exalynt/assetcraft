"""Where a sound can be joined to itself, and the join."""
import numpy as np
import pytest

from assetcraft.sound import loop

RATE = 48000
BAR = 2 * RATE


@pytest.fixture(scope="module")
def tune():
    """A bar of 2 seconds, eight times with noise over it, and then silence."""
    rng = np.random.default_rng(1)
    t = np.arange(RATE // 4) / RATE
    bar = np.concatenate([np.sin(2 * np.pi * f * t) * np.exp(-9 * t) for f in rng.choice([220, 262, 330, 392, 440, 523], 8)])
    assert len(bar) == BAR
    return np.concatenate([np.tile(bar, 8) + rng.normal(0, 0.002, 8 * BAR), np.zeros(5 * RATE)])


@pytest.fixture(scope="module")
def places(tune):
    bands, silent = loop.loudness(tune, RATE)
    _, first, second = loop.places(bands, silent, round(7 * RATE / loop.HOP), 94, 20)[0]
    first, second = (x * loop.HOP + 2 * loop.HOP for x in (first, second))
    return first, loop.aligned(tune, RATE, first, second)


def test_it_goes_back_by_whole_bars(places):
    first, second = places
    bars = (second - first) / BAR
    assert bars >= 3.4 and abs(bars - round(bars)) * BAR < 10


def test_it_never_joins_in_the_silence_at_the_end(places):
    assert places[1] < 8 * BAR


# docqet:verifies capability:loop-sound
def test_the_join_has_no_click_and_is_as_loud_as_the_rest(tune, places):
    first, second = places
    out = loop.joined(tune[:, None], first, second, RATE // 4)[:, 0]
    assert abs(out[0] - out[-1]) < 0.2
    assert 0.8 < out[-RATE // 4:].std() / tune[first - RATE // 4:first].std() < 1.2


def test_without_a_fade_it_is_the_piece_itself(tune):
    assert (loop.joined(tune[:, None], 100, 900, 0)[:, 0] == tune[100:900]).all()
