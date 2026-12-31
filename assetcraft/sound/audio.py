"""What every sound shares: how loud it's made, and the kinds of file it can be."""
import argparse
from pathlib import Path

from ..shared.files import drafts_in

# How loud every sound, spoken line and piece of music is made, in LUFS. Any higher, and short sharp ones, such as a click, clip before they get there.
LEVEL = -23.0
SOUNDS = (".mp3", ".opus", ".ogg", ".flac", ".wav")


def lufs(text):
    """What --level and --to take: LUFS, or None for `off`."""
    if text == "off":
        return None
    if not -60 <= float(text) <= -5:
        raise argparse.ArgumentTypeError("it's from -60 to -5")
    return float(text)


def folder_for(path):
    """Where another version of this sound goes: beside it, but for one that's published, a new version of which is a draft."""
    path = path.resolve()
    return drafts_in(path.parents[3]) / path.parent.name if path.parts[-4:-2] == (".assetcraft", "published") else path.parent


def audio_out(graph, node_id, audio_ref):
    """Add the node that hands back audio, as FLAC. `samples` makes an MP3 or Opus of it, since ComfyUI would keep those for good."""
    graph[node_id] = {"class_type": "PreviewAudio", "inputs": {"audio": audio_ref}}


def audio_seconds(p):
    """Length of an MP3, FLAC or WAV, from its header; None for other formats."""
    b = Path(p).read_bytes()[:65536]
    tag = max(b.find(b"Xing"), b.find(b"Info"))  # in an MP3's first frame, with how many frames there are
    start = b.rfind(b"\xff", 0, max(tag, 0))
    while start > 0 and b[start + 1] & 0xE0 != 0xE0:
        start = b.rfind(b"\xff", 0, start)
    if Path(p).suffix.lower() == ".mp3":
        if tag < 0 or start < 0 or not b[tag + 7] & 1:
            return None
        full = b[start + 1] >> 3 & 3 == 3
        rate = (44100, 48000, 32000, 0)[b[start + 2] >> 2 & 3] // (1 if full else 2 if b[start + 1] >> 3 & 3 == 2 else 4)
        return int.from_bytes(b[tag + 8:tag + 12], "big") * (1152 if full else 576) / rate if rate else None
    if b[:4] == b"fLaC":
        info = b[8:8 + 34]
        rate = (info[10] << 12) | (info[11] << 4) | (info[12] >> 4)
        total = ((info[13] & 0x0F) << 32) | int.from_bytes(info[14:18], "big")
        return total / rate if rate else None
    if b[:4] == b"RIFF":
        import wave
        with wave.open(str(p)) as w:
            return w.getnframes() / w.getframerate()
    return None
