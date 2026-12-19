"""Whether everything's there: the skills, ComfyUI, the GPU and the models."""
import json

from ..shared import aseprite
from ..shared.comfyui import (
    BASE,
    CLONE_NODE,
    CUTOUT_MODEL,
    FLUX_MODEL,
    FLUX_TEXT,
    FLUX_VAE,
    LORA,
    MUSIC_MODEL,
    SFX_MODEL,
    SFX_TEXT,
    WAN_FAST,
    WAN_MODEL,
    WAN_PIXEL,
    WAN_TEXT,
    WAN_VAE,
    call,
)
from ..sound.voices import profiles
from .skills import summary


def status():
    print(summary())
    print(aseprite.summary(), flush=True)
    stats = json.loads(call("/system_stats"))
    queue = json.loads(call("/queue"))
    dev = stats.get("devices", [{}])[0]
    print(f"ComfyUI {stats['system'].get('comfyui_version')} at {BASE}: up")
    print(f"queue: {len(queue.get('queue_running', []))} running, {len(queue.get('queue_pending', []))} waiting")
    if dev.get("vram_total"):
        used = (dev["vram_total"] - dev.get("vram_free", 0)) / 2**30
        print(f"GPU {dev.get('name', '').split(' : ')[0].removeprefix('cuda:0 ')}: {used:.1f} of {dev['vram_total'] / 2**30:.1f} GiB in use (all programs)")
    parts = ("high", "low")
    need = {"diffusion_models": [FLUX_MODEL, *map(WAN_MODEL.format, parts)], "text_encoders": [FLUX_TEXT, SFX_TEXT, WAN_TEXT],
            "vae": [FLUX_VAE, WAN_VAE], "loras": [LORA, WAN_PIXEL, *map(WAN_FAST.format, parts)], "checkpoints": [SFX_MODEL, MUSIC_MODEL],
            "background_removal": [CUTOUT_MODEL]}
    missing = []
    for folder, names in need.items():
        have = set(json.loads(call(f"/models/{folder}")))
        missing += [f"{folder}/{n}" for n in names if n not in have]
    nodes = json.loads(call(f"/object_info/{CLONE_NODE}"))
    if CLONE_NODE not in nodes:
        missing.append("the ComfyUI-Qwen-TTS node pack")
    print("models:", "all there" if not missing else "MISSING " + ", ".join(missing))
    print("voice profiles:", ", ".join(p["name"] for p in profiles()) or "none")
