"""The standard sizes."""
import sys

# The only frame sizes a finished sprite or effect comes in. All are squares, and scenes are these.
# docqet:implements rule:drawn-art-has-a-standard-size
SIZES = (16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512)
SCENES = ((320, 180), (427, 240), (640, 360))


def fit_size(*lengths):
    """The smallest standard size these fit in."""
    return next((s for s in SIZES if s >= max(lengths)), None) or sys.exit(f"{max(lengths)} pixels is over the largest size, {SIZES[-1]}.")
