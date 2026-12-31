"""Which frames of a long animation a close look has."""
import pytest

from assetcraft.project.look import telling


# docqet:verifies capability:look-closely
@pytest.mark.parametrize("cued, most", [([], 24), ([7], 24), ([7, 8, 41], 6), (range(5, 15), 8), ([3], 2), ([3, 4], 2)])
def test_a_frame_with_a_cue_is_never_left_out(cued, most):
    steps = [(n, (n, n, 80, ["hit"] if n in cued else [])) for n in range(49)]
    kept = [n for n, _ in telling(steps, most)]
    assert set(cued) <= set(kept) and kept == sorted(set(kept)) and len(kept) == max(most, len(cued))
