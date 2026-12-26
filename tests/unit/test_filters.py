"""Filters, which change how a sound sounds, and what --filter takes."""
import numpy as np
import pytest
from scipy import signal

from assetcraft.sound import filters

RATE = 24000  # what Qwen3-TTS makes


def word(seconds=2.0, hertz=180):
    """A tone that swells and fades, as a word does."""
    t = np.arange(round(seconds * RATE)) / RATE
    return (np.sin(2 * np.pi * hertz * t) * np.exp(-((t - seconds / 2) / (seconds / 4)) ** 2) * 0.5)[:, None]


def pitch_of(sound):
    middle = sound[len(sound) // 4:-len(sound) // 4, 0]
    return np.argmax(np.abs(np.fft.rfft(middle * np.hanning(len(middle))))) * RATE / len(middle)


def test_the_robot_that_was_picked_by_ear_sounds_as_it_did():
    x = word()[:, 0]
    t = np.arange(len(x)) / RATE
    y = (1 - 0.85) * x + 0.85 * x * np.sin(2 * np.pi * 55 * t)
    delay = int(RATE * 9 / 1000)
    a = np.zeros(delay + 1)
    a[0], a[delay] = 1, -0.6
    z = signal.lfilter([1.0], a, y)
    z *= np.max(np.abs(x)) / np.max(np.abs(z))
    got = filters.apply(word(), RATE, [filters.parse("ring hz=55 mix=0.85"), filters.parse("comb ms=9 feedback=0.6")])
    assert got[:len(x), 0] == pytest.approx(z, abs=1e-12)


@pytest.mark.parametrize("name", filters.FILTERS)
def test_each_comes_out_the_same_again_and_as_loud_at_its_peak(name):
    stereo = np.repeat(word(), 2, axis=1) * [1, 0.5]
    once, twice = (filters.apply(stereo, RATE, [filters.parse(name)]) for _ in range(2))
    assert np.array_equal(once, twice) and once.shape[1] == 2
    assert filters.peak(once) == pytest.approx(filters.peak(stereo))


@pytest.mark.parametrize("name", ["comb", "echo", "reverb"])
def test_what_rings_on_after_it_is_kept_until_it_cannot_be_heard(name):
    sound = word()
    sound[-RATE // 10:] = 0.5  # it ends while it's loud, as a cut-off word does
    out = filters.apply(sound, RATE, [filters.parse(f"{name} mix=1")])
    assert len(out) > len(sound) and np.abs(out[-1]).max() < 1e-3


@pytest.mark.parametrize("told, hertz, seconds", [
    ("pitch semitones=-5", 180 * 2 ** (-5 / 12), 2),
    ("pitch semitones=7", 180 * 2 ** (7 / 12), 2),
    ("speed by=2", 360, 1),
    ("reverse", 180, 2),
])
def test_a_tone_comes_out_as_high_and_as_long_as_it_should(told, hertz, seconds):
    out = filters.apply(word(hertz=180), RATE, [filters.parse(told)])
    assert pitch_of(out) == pytest.approx(hertz, rel=0.02) and len(out) / RATE == pytest.approx(seconds, abs=0.01)


def test_a_lowpass_takes_the_highs_away_and_a_highpass_the_lows():
    both = word(hertz=200) + word(hertz=6000)
    low, high = (filters.apply(both, RATE, [filters.parse(f)]) for f in ("lowpass hz=1000", "highpass hz=1000"))
    assert pitch_of(low) == pytest.approx(200, rel=0.02) and pitch_of(high) == pytest.approx(6000, rel=0.02)


def test_one_is_kept_with_all_of_its_settings():
    assert filters.parse("ring hz=40") == {"ring": {"hz": 40.0, "mix": 0.85}}
    assert filters.parse("crush bits=4") == {"crush": {"bits": 4, "hz": 8000.0, "mix": 1.0}}
    assert filters.parse("none") is None
    assert filters.checked([{"ring": {"hz": 40}}]) == [filters.parse("ring hz=40")]
    assert filters.parse(filters.said(filters.parse("eq db=-3 q=2"))) == filters.parse("eq db=-3 q=2")


@pytest.mark.parametrize("told", [
    pytest.param("wobble", id="no such filter"),
    pytest.param("ring speed=2", id="no such setting"),
    pytest.param("ring hz=0", id="below its lowest"),
    pytest.param("comb feedback=1", id="what never fades"),
    pytest.param("ring hz=fast", id="not a number"),
    pytest.param("ring hz=nan", id="nan"),
    pytest.param("crush bits=4.5", id="not a whole number"),
    pytest.param("ring hz", id="a setting without a value"),
    pytest.param("", id="nothing"),
])
def test_what_isnt_a_filter_is_refused(told):
    with pytest.raises(ValueError):
        filters.parse(told)


@pytest.mark.parametrize("kept", [
    pytest.param({"ring": {"hz": 40}}, id="not a list"),
    pytest.param([{"ring": {"hz": 40}, "comb": {}}], id="two in one"),
    pytest.param([{"ring": 40}], id="settings that aren't a mapping"),
    pytest.param([{"ring": {"hz": True}}], id="a setting that's true"),
])
def test_what_a_profile_keeps_that_isnt_filters_is_refused(kept):
    with pytest.raises(ValueError):
        filters.checked(kept)
