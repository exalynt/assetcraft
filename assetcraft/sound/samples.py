"""The samples of a sound file, to read and to write."""
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from ..shared.comfyui import run, upload_hashed
from .audio import audio_out


def read(path):
    """Its samples, a column for each channel, and how many there are in a second."""
    with tempfile.TemporaryDirectory() as tmp:
        if path.suffix.lower() != ".flac":
            graph = {"in": {"class_type": "LoadAudio", "inputs": {"audio": upload_hashed(path, "encode")}}}
            audio_out(graph, "out", ["in", 0], "flac")
            (_, blob), = run(graph)
            path = Path(tmp) / "in.flac"
            path.write_bytes(blob)
        raw = Path(tmp) / "out.f32"
        done = subprocess.run(["node", str(Path(__file__).with_name("flac.mjs")), str(path), str(raw)], capture_output=True, text=True)
        if done.returncode:
            sys.exit(f"{path.name} can't be read: {done.stderr.strip()[-500:]}")
        info = json.loads(done.stdout)
        return np.fromfile(raw, "<f4").reshape(-1, info["channels"]), info["rate"]


def write(path, sound, rate):
    """Through ComfyUI, for an MP3 or Opus."""
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "loop.wav"
        with wave.open(str(raw), "wb") as w:
            w.setnchannels(sound.shape[1])
            w.setsampwidth(4)
            w.setframerate(rate)
            w.writeframes((np.clip(sound, -1, 1).astype(float) * (2**31 - 1)).astype("<i4").tobytes())
        graph = {"in": {"class_type": "LoadAudio", "inputs": {"audio": upload_hashed(raw, "encode")}}}
        audio_out(graph, "out", ["in", 0], path.suffix[1:])
        (_, blob), = run(graph)
    path.write_bytes(blob)
