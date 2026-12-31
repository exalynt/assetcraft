"""Filters, which change how a sound sounds, and what --filter takes."""
import numpy as np
import pytest
from scipy import signal

from assetcraft.sound import filters, layers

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
    told = "layer tone" if name == "layer" else name
    once, twice = (filters.apply(stereo, RATE, [filters.parse(told)]) for _ in range(2))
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


def line():
    """Two words with a pause between them, from 0.8 to 1.3 s."""
    quiet = np.zeros((RATE // 5, 1))
    return np.concatenate([quiet, word(0.6), np.zeros((RATE // 2, 1)), word(0.6), quiet])


def heard_at(sound, hertz=1000):
    """From when to when a tone of that pitch is in it, in seconds, by 10 ms."""
    parts = np.abs(np.fft.rfft(sound[:len(sound) // 240 * 240, 0].reshape(-1, 240), axis=1))[:, round(hertz / 100)]
    on = np.flatnonzero(parts > parts.max() / 4)
    return on[0] / 100, (on[-1] + 1) / 100


@pytest.mark.parametrize("place, starts, ends, seconds", [
    ("under", 0, 2.1, 2.1),
    ("before", 0, 0.1, 2.4),
    ("after", 2.3, 2.4, 2.4),
    ("pauses", 1.0, 1.1, 2.1),
    ("at at=300", 0.3, 0.4, 2.1),
])
def test_a_layer_is_heard_where_it_is_put(place, starts, ends, seconds):
    out = filters.apply(line(), RATE, [filters.parse(f"layer tone ms=100 place={place}")])
    assert heard_at(out) == pytest.approx((starts, ends), abs=0.02) and len(out) / RATE == pytest.approx(seconds, abs=0.01)


# docqet:verifies capability:layer-sound
def test_a_layer_that_ducks_is_quieter_while_the_sound_is_loud():
    out = filters.apply(line(), RATE, [filters.parse("layer tone place=under mix=1 duck=1")]) - line()
    under, between = (np.abs(out[round(t * RATE):round(t * RATE) + 240]).max() for t in (0.5, 1.05))
    assert under < between / 10


def test_each_place_has_one_of_the_sounds_by_its_key_the_same_each_time(monkeypatch):
    monkeypatch.setattr(layers, "loaded", lambda name, rate, channels: layers.toned(rate, channels, "sine", 1000 if name == "a/beep" else 2000, 0, 100))
    chain = [filters.full("layer", {"sound": "a/beep,a/other", "place": "before"})]
    once, twice = ([filters.apply(line(), RATE, chain, key=f"1:line {n}") for n in range(8)] for _ in range(2))
    assert all(np.array_equal(a, b) for a, b in zip(once, twice))

    def which(sound):
        first = np.abs(np.fft.rfft(sound[:2400, 0]))
        return "a/beep" if first[100] > first[200] else "a/other"  # 1000 and 2000 Hz, in 10 Hz steps
    assert {which(s) for s in once} == {"a/beep", "a/other"}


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
    pytest.param("layer", id="a layer of nothing"),
    pytest.param("layer beep", id="a layer of what isn't <object>/<asset>"),
    pytest.param("layer tone,drone/beep", id="a tone among sounds"),
    pytest.param("layer tone place=over", id="no such place"),
    pytest.param("layer tone place=at", id="place=at without when"),
    pytest.param("layer tone at=300", id="at= somewhere else"),
    pytest.param("layer tone wave=noise", id="no such wave"),
    pytest.param("layer drone/beep hz=440", id="a tone's setting on a sound"),
    pytest.param("ring drone/beep", id="a sound on another filter"),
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
