"""The part of a sound that's kept, and how loud a very short one comes out."""
import numpy as np
import pytest

from assetcraft.cli.cut import fades
from assetcraft.sound import level, samples
from assetcraft.sound.cut import part, span

RATE = 24000
STEPS = np.repeat(np.arange(1, 101) / 100, RATE // 100)[:, None]  # a second, where each 10 ms has a height of its own


def test_it_keeps_what_was_between_the_two():
    assert np.array_equal(part(STEPS, RATE, 200, 500, (0, 0)), STEPS[4800:12000])


def test_it_fades_from_nothing_to_nothing_and_leaves_the_middle():
    faded, whole = part(STEPS, RATE, 200, 500, (10, 20)), STEPS[4800:12000]
    assert faded[0] == faded[-1] == 0 and np.array_equal(faded[240:-480], whole[240:-480])
    assert (faded[1:240] < whole[1:240]).all() and (faded[-480:] < whole[-480:]).all()


@pytest.mark.parametrize("start, end, kept", [(0, 400, (0, 400)), (400, None, (400, 1000)), (400, 5000, (400, 1000))])
def test_an_end_that_is_not_given_or_is_too_late_is_the_sounds_own(start, end, kept):
    assert span(start, end, 1.0) == kept


@pytest.mark.parametrize("start, end", [(400, 400), (500, 400), (1000, None)], ids=["nothing", "backwards", "after it"])
def test_what_is_not_in_the_sound_is_refused(start, end):
    with pytest.raises(ValueError):
        span(start, end, 1.0)


def test_fades_longer_than_what_is_kept_are_refused():
    with pytest.raises(ValueError):
        part(STEPS, RATE, 200, 280, (50, 50))


@pytest.mark.parametrize("text", ["10", "10,", "-1,10", "a,b", "1,2,3"])
def test_a_fade_is_two_numbers(text):
    assert fades("10,20") == (10, 20)
    with pytest.raises(ValueError):
        fades(text)


@pytest.mark.parametrize("kind", ["voice", "sfx"])
@pytest.mark.parametrize("ms", [80, 240])
def test_a_very_short_one_is_as_loud_as_the_rest_by_its_loudest_moment(tmp_path, ms, kind):
    tone = np.sin(2 * np.pi * 440 * np.arange(RATE) / RATE)[:, None] * 0.05
    level.save(tmp_path / "cut.mp3", part(tone, RATE, 300, 300 + ms, (10, 10)), RATE, kind, -23)
    sound, rate = samples.read(tmp_path / "cut.mp3")
    assert len(sound) / rate * 1000 == pytest.approx(ms, abs=1) and level.loudness(sound, rate, True) == pytest.approx(-23, abs=0.3)
