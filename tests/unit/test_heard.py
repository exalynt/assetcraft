"""When a sound is really heard, and which moments of a scene are shown."""
import numpy as np

from assetcraft.scenes.preview import MOMENTS, moments_of
from assetcraft.sound.heard import heard

RATE = 44100


def test_a_sound_is_heard_from_where_it_starts_and_is_loudest_at_its_peak():
    sound = np.zeros((RATE, 1))
    tone = np.sin(np.arange(RATE) / 5)
    sound[RATE // 5:RATE // 2, 0] = tone[:RATE // 2 - RATE // 5] * 0.2
    sound[RATE * 3 // 10:RATE * 7 // 20, 0] = tone[:RATE * 7 // 20 - RATE * 3 // 10] * 0.9
    found = heard(sound, RATE)
    assert abs(found["starts"] - 200) <= 15 and 290 <= found["loudest"] <= 355 and abs(found["ends"] - 500) <= 30


def test_silence_is_never_heard():
    assert heard(np.zeros((RATE, 1)), RATE) is None


def scene(length, *says):
    return {"script": {"length": length, "says": [[at, "something"] for at in says], "steps": [], "sounds": [], "tracks": []}}


def test_a_long_wait_has_moments_in_it_too():
    moments = moments_of(scene(6000, 0, 500))
    assert {0, 500} <= set(moments) and len(moments) <= MOMENTS
    assert max(b - a for a, b in zip(sorted(moments), sorted(moments)[1:])) < 1500


def test_there_are_never_too_many():
    assert len(moments_of(scene(60000, *range(0, 60000, 100)))) <= MOMENTS
