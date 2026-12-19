"""The samples of a sound file, to read and to write. It's done here, with the library that ComfyUI uses for it too."""
import io
import sys
from math import gcd

import av
import numpy as np

OPUS = (8000, 12000, 16000, 24000, 48000)  # the only rates it has


def read(path):
    """Its samples, a column for each channel, and how many there are in a second."""
    try:
        with av.open(path if isinstance(path, io.BytesIO) else str(path)) as file:
            stream = file.streams.audio[0]
            rate, to_float = stream.codec_context.sample_rate, av.AudioResampler(format="fltp")
            blocks = [part.to_ndarray() for frame in file.decode(stream) for part in to_float.resample(frame)]
        return np.concatenate(blocks, axis=1).T, rate
    except (av.FFmpegError, IndexError, ValueError) as e:
        sys.exit(f"{path} can't be read: {e}")


def read_made(flac):
    """The same, of what ComfyUI gave back."""
    return read(io.BytesIO(flac))


def write(path, sound, rate, kind=None):
    """As an MP3, Opus or FLAC: by its name, unless it's given."""
    kind, sound = kind or path.suffix[1:].lower(), np.clip(sound, -1, 1)
    if kind == "opus" and rate not in OPUS:
        from scipy import signal
        to = next((r for r in OPUS if r > rate), OPUS[-1])
        sound, rate = signal.resample_poly(sound, to // gcd(to, rate), rate // gcd(to, rate), axis=0), to
    layout, out = "mono" if sound.shape[1] == 1 else "stereo", io.BytesIO()
    with av.open(out, "w", format=kind) as file:
        stream = file.add_stream({"mp3": "libmp3lame", "opus": "libopus", "flac": "flac"}[kind], rate=rate, layout=layout)
        if kind == "mp3":
            stream.codec_context.qscale = 1  # V0
        elif kind == "opus":
            stream.bit_rate = 128000
        frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(sound, "float32").reshape(1, -1), format="flt", layout=layout)
        frame.sample_rate, frame.pts = rate, 0
        file.mux(stream.encode(frame))
        file.mux(stream.encode(None))
    path.write_bytes(out.getvalue())
