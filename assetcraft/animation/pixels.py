"""Wan's frames back to true pixels."""
import numpy as np
from PIL import Image
from scipy import ndimage

from ..pictures.parts import EMPTY, most
from ..shared.palette import nearest, pick_palette

AROUND = np.ones((3, 3))


def brightness(rgb):
    return rgb[..., :3].astype(int) @ np.array([3, 6, 1]) / 10


def rim_of(solid):
    return solid & ~ndimage.binary_erosion(solid)


# docqet:implements rule:animation-keeps-its-sprite rule:finished-art-is-true-pixels
def to_pixels(picture, pal, accents, outlined, whole, fine):
    """One of Wan's frames as a sprite: true pixels, only the sprite's own colors, and nothing half clear."""
    a = np.asarray(picture).astype(int)
    edge = np.r_[a[:6].reshape(-1, 3), a[:, :6].reshape(-1, 3)]
    off = np.abs(a - np.median(edge, 0)).max(2)
    label, _ = ndimage.label(off < 26)
    outside = np.unique(np.r_[label[0], label[-1], label[:, 0], label[:, -1]])
    solid = ~np.isin(label, outside[outside > 0])
    label, count = ndimage.label((off < 16) & solid)  # background caught between arms or legs
    if count:
        solid &= ~np.isin(label, 1 + np.nonzero(ndimage.sum(label > 0, label, range(1, count + 1)) >= 1.5 * fine**2)[0])
    q = np.full(solid.shape, EMPTY)
    if solid.any():
        q[solid] = nearest(a[solid], pal)
    for channel, colors in accents:  # a small lamp's color only where Wan drew it, not on a pale edge
        others = [c for c in range(3) if c != channel]
        wrong = solid & np.isin(q, colors) & (a[..., channel] <= a[..., others].max(-1) + 18)
        rest = np.setdiff1d(np.arange(len(pal)), colors)
        if wrong.any():
            q[wrong] = rest[nearest(a[wrong], pal[rest])]
    g = most(q, len(pal), fine)
    solid = g != EMPTY
    label, count = ndimage.label(solid, AROUND)
    if count > 1:
        sizes = ndimage.sum(solid, label, range(1, count + 1))
        # Wan draws a shadow under whatever leaves the ground.
        solid &= label == 1 + sizes.argmax() if whole else np.isin(label, 1 + np.nonzero(sizes >= 12)[0])
    out = np.zeros((*g.shape, 4), "uint8")
    out[solid, :3], out[solid, 3] = pal[g[solid]], 255
    if outlined:  # where the outline mixed with the grey it came out pale, so it takes the darkest pixel beside it
        light = np.where(solid, brightness(out), 999)
        for y, x in zip(*np.nonzero(rim_of(solid) & (light > 60))):
            near = light[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
            v, u = np.unravel_index(near.argmin(), near.shape)
            out[y, x, :3] = pal[g[max(0, y - 1) + v, max(0, x - 1) + u]]
    return out


def clean(d, s):
    """Every frame of the clip as a sprite, kept in drawings.npy."""
    first = np.asarray(Image.open(d / "sprite.png").convert("RGBA"))
    solid = first[..., 3] > 0
    pal = np.asarray(pick_palette(first[solid][:, :3], 40)).astype(int)
    own = nearest(first[solid][:, :3], pal)
    accents = []
    for channel in (1, 2):
        others = [c for c in range(3) if c != channel]
        colors = np.nonzero(pal[:, channel] > pal[:, others].max(1) + 15)[0]
        if len(colors) and np.isin(own, colors).mean() < 0.05:
            accents.append((channel, colors))
    outlined = (brightness(first)[rim_of(solid)] <= 60).mean() > 0.6
    whole = ndimage.label(solid, AROUND)[1] == 1 and not s["pieces"]
    files = sorted((d / "raw").glob("*.png"))
    frames = np.array([to_pixels(Image.open(f).convert("RGB"), pal, accents, outlined, whole, s["fine"]) for f in files])
    np.save(d / "drawings.npy", frames)
    return frames
