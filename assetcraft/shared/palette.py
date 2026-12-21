"""Colors: how different two look, and the few that stand for a picture."""
import re
import sys
from pathlib import Path

from .files import is_file


def oklab(rgb):
    """sRGB 0-255 to OKLab, where distance is how different two colors look."""
    import numpy as np

    c = np.asarray(rgb, np.float32) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    lms = np.cbrt(c @ np.array([[0.41222147, 0.2119035, 0.08830246], [0.53633254, 0.6806995, 0.28171884],
                                [0.05144599, 0.10739696, 0.6299787]], np.float32))
    return lms @ np.array([[0.21045426, 1.9779985, 0.02590404], [0.7936178, -2.4285922, 0.78277177],
                           [-0.00407205, 0.4505937, -0.80867577]], np.float32)


def nearest(rgb, palette):
    """The index of the palette color that looks closest to each pixel."""
    import numpy as np

    flat, pal = rgb.reshape(-1, 3), oklab(palette)
    parts = [((oklab(flat[i:i + 65536])[:, None] - pal) ** 2).sum(-1).argmin(1) for i in range(0, len(flat), 65536)]
    return np.concatenate(parts).reshape(rgb.shape[:-1])


def pick_palette(pixels, count):
    """The colors that best stand for these pixels (k-means), keeping small bright ones like eyes and lights."""
    import numpy as np

    rng = np.random.default_rng(1)
    if len(pixels) > 20000:
        pixels = pixels[rng.choice(len(pixels), 20000, replace=False)]
    unique = np.unique(pixels, axis=0)
    if len(unique) <= count:
        return unique
    lab = oklab(pixels)
    centers = lab[:1]
    while len(centers) < count:  # start from colors far from those already picked
        far = ((lab[:, None] - centers) ** 2).sum(-1).min(1).astype(float)
        centers = np.vstack([centers, lab[rng.choice(len(lab), p=far / far.sum())]])
    for _ in range(15):
        nearest_center = ((lab[:, None] - centers) ** 2).sum(-1).argmin(1)
        centers = np.array([lab[nearest_center == i].mean(0) if (nearest_center == i).any() else c
                            for i, c in enumerate(centers)])
    nearest_center = ((lab[:, None] - centers) ** 2).sum(-1).argmin(1)
    return np.array([np.median(pixels[nearest_center == i], axis=0) for i in np.unique(nearest_center)]).round()


def read_palette(text):
    """Colors from "#aabbcc,#ddeeff", or every color of a finished pixel-art image."""
    import numpy as np
    from PIL import Image

    if is_file(Path(text)):
        a = np.asarray(Image.open(text).convert("RGBA"))
        colors = np.unique(a[a[..., 3] > 0][:, :3], axis=0)
        if len(colors) > 256:
            sys.exit(f"{text} has {len(colors)} colors, so it isn't finished pixel art. Pixelate it first.")
        return colors
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}(,#?[0-9a-fA-F]{6})*", text):
        sys.exit("--palette is hex colors, as in #aabbcc,#ddeeff, or a pixel-art image to take them from.")
    return np.array([[int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for c in text.split(",")])
