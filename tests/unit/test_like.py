"""What a variation of a sound starts from has to be something that the model can make."""
import numpy as np
import pytest

from assetcraft.sound.like import BLOCK, LEAST, RATE, whole


@pytest.mark.parametrize("seconds, rate, channels", [(0.3, 44100, 2), (1.0, 44100, 2), (1.0, 48000, 1), (1.5, 24000, 1), (3, 44100, 6)])
def test_it_is_whole_blocks_in_stereo_and_no_shorter_than_it_was(seconds, rate, channels):
    sound = whole(np.full((round(seconds * rate), channels), 0.1), rate)
    assert sound.shape[1] == 2 and len(sound) % BLOCK == 0 and len(sound) >= max(LEAST * BLOCK, int(seconds * RATE))
