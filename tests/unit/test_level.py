"""How loud a sound is, and an MP3's volume changed without encoding it again."""
import numpy as np
import pytest

from assetcraft.sound import level


def tone(rate, seconds=20):
    return np.sin(2 * np.pi * 997 * np.arange(seconds * rate) / rate)[:, None]


@pytest.mark.parametrize("rate", [44100, 48000])
class TestLoudness:
    @pytest.mark.parametrize("moment", [True, False])
    def test_a_full_tone_in_one_of_two_channels(self, rate, moment):
        assert level.loudness(tone(rate) * [1, 0], rate, moment) == pytest.approx(-3.01, abs=0.05)  # ITU-R BS.1770's own example

    def test_one_channel_comes_out_of_both_speakers(self, rate):
        assert level.loudness(tone(rate) * 10 ** (-23 / 20), rate, False) == pytest.approx(-23, abs=0.05)

    def test_pauses_do_not_count(self, rate):
        quiet = tone(rate) * 10 ** (-23 / 20)
        assert level.loudness(np.concatenate([quiet, quiet * 0, quiet * 0.05]), rate, False) == pytest.approx(-23, abs=0.2)

    def test_silence_has_none(self, rate):
        assert level.loudness(tone(rate) * 0, rate, True) is None


def test_a_peak_can_be_between_two_samples():
    sound = np.sin(np.pi / 2 * np.arange(48000) + np.pi / 4)[:, None]
    assert np.abs(sound).max() < 0.71
    assert level.peak(sound) == pytest.approx(0, abs=0.3)


@pytest.mark.parametrize("loud, top, to, gain, held", [(-30, -20, -23, 7, False), (-30, -5, -23, 4, True), (-10, -3, -23, -13, False)])
def test_no_peak_goes_over_the_top(loud, top, to, gain, held):
    assert level.gain_for(loud, top, to) == (gain, held)


class TestMp3:
    """Its frames: one that says how long it is, and two with sound, where each part is at 100 but for a silent one."""
    HEAD = bytes([0xFF, 0xFB, 0x90, 0x00])
    SIDE = sum(((0 if part == 3 else 500) << 47 | 100 << 30) << 256 - 20 - 59 * (part + 1) for part in range(4))
    INFO = (HEAD + bytes(32) + b"Info").ljust(417, b"\0")
    SONG = INFO + (HEAD + SIDE.to_bytes(32, "big")).ljust(417, b"\x55") * 2

    def test_every_part_with_sound_is_turned_up(self):
        louder = level.turned(self.SONG, 3)
        assert int.from_bytes(louder[421:453], "big") - self.SIDE == sum(3 << 30 + 256 - 20 - 59 * (part + 1) for part in range(3))

    def test_nothing_else_changes(self):
        louder = level.turned(self.SONG, 3)
        assert len(louder) == len(self.SONG) and louder[:417] == self.INFO
        assert level.turned(louder, -3) == self.SONG

    @pytest.mark.parametrize("blob", [b"", INFO, b"not a sound"])
    def test_one_without_sound_is_told(self, blob):
        with pytest.raises(ValueError):
            level.turned(blob, 1)
