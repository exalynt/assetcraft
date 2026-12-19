"""What Wan is asked for."""
from ..shared import comfyui, sizes
from ..shared.comfyui import upload_hashed

SIZES = [s for s in sizes.SIZES if 32 <= s <= 256]
VIDEO = 640  # about how wide the picture Wan works on is. At 768x768 the character flashed dark and bright
LOOK = "Pixel art game sprite, crisp dark outlines, flat colors, plain flat grey background, fixed camera, full body in view."
KEEP = "It keeps the same size and the same parts. No smoke, no fire, no sparks, no dust."
KINDS = {
    # what Wan is told before the movement, and how it has to end
    "attack": ("Fast, snappy game attack animation with strong exaggerated poses.", "and it is back in its starting pose at the end"),
    "action": ("Snappy game animation with clear, exaggerated poses.", "and it is back in its starting pose at the end"),
    "change": ("Snappy game animation with clear, exaggerated poses.", "and it holds its final pose at the end"),
    "loop": ("Seamless looping game animation, on the spot, staying in the middle of the picture.", "repeating at a steady pace"),
}
DRAWINGS = {"attack": 12, "action": 12, "change": 12, "loop": 8}


def video_pixels(size):
    """How many of the video's pixels one of the sprite's takes. Wan needs sides that divide by 16."""
    return next(k for k in range(VIDEO // size, 0, -1) if k * size % 16 == 0)


def graph(s, first):
    strong, steps, cut = s["strong"], 8 if s["strong"] else 4, 4 if s["strong"] else 2
    side = s["size"] * s["fine"]
    picture = upload_hashed(first, "motion")
    g = {
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": comfyui.WAN_TEXT, "type": "wan", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": comfyui.WAN_VAE}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": s["prompt"], "clip": ["clip", 0]}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text":
                "blurry, smooth shading, photo, 3d render, camera movement, zoom, pan, background change, extra limbs, deformed, text, "
                "watermark, static, morphing"}},
        "first": {"class_type": "LoadImage", "inputs": {"image": picture}},
    }
    cond = {"positive": ["pos", 0], "negative": ["neg", 0], "vae": ["vae", 0], "width": side, "height": side,
            "length": s["frames"], "batch_size": 1, "start_image": ["first", 0]}
    returns = s["kind"] in ("attack", "action")
    if returns:
        cond["end_image"] = ["first", 0]
    g["cond"] = {"class_type": "WanFirstLastFrameToVideo" if returns else "WanImageToVideo", "inputs": cond}
    latent = ["cond", 2]
    for part, start, end in (("high", 0, cut), ("low", cut, steps)):
        high = part == "high"
        g[part] = {"class_type": "UNETLoader", "inputs": {"unet_name": comfyui.WAN_MODEL.format(part), "weight_dtype": "default"}}
        g[part + "-pixel"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": [part, 0], "lora_name": comfyui.WAN_PIXEL, "strength_model": 1.0}}
        model = [part + "-pixel", 0]
        if not (strong and high):  # the speed LoRA makes the movement small and smooth
            g[part + "-fast"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
                "model": model, "lora_name": comfyui.WAN_FAST.format(part), "strength_model": 1.0}}
            model = [part + "-fast", 0]
        g[part + "-shift"] = {"class_type": "ModelSamplingSD3", "inputs": {"model": model, "shift": 5.0}}
        g[part + "-steps"] = {"class_type": "KSamplerAdvanced", "inputs": {
            "model": [part + "-shift", 0], "add_noise": "enable" if high else "disable", "noise_seed": s["seed"], "steps": steps,
            "cfg": 3.5 if strong and high else 1.0, "sampler_name": "euler", "scheduler": "simple", "positive": ["cond", 0],
            "negative": ["cond", 1], "latent_image": latent, "start_at_step": start, "end_at_step": end,
            "return_with_leftover_noise": "enable" if high else "disable"}}
        latent = [part + "-steps", 0]
    g["decode"] = {"class_type": "VAEDecode", "inputs": {"samples": latent, "vae": ["vae", 0]}}
    g["out"] = {"class_type": "PreviewImage", "inputs": {"images": ["decode", 0]}, "_meta": {"title": f"{s['name']}, {s['frames']} frames"}}
    return g
