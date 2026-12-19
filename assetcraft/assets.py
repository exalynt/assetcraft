"""Pictures, sounds, voices and music from the local ComfyUI (see docs/comfyui.md), and what every module shares.

What's made goes to <repo>/.assets/<thing>/ for --name <thing>/<what>, with
every request logged to prompts.jsonl beside them.
"""
import argparse
import datetime
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Annotated, Literal

import typer

from . import command

BASE = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188")
# What's kept between runs: saved voices, each clip Wan made, and pages of frames for an agent to look at.
HOME = Path(os.environ.get("ASSETCRAFT_HOME", Path.home() / ".local" / "share" / "assetcraft"))
VOICES = HOME / "voices"
JOB = "assetcraft-"  # starts the client id of each job, so `clean` knows which of ComfyUI's are ours

FLUX_MODEL = "flux-2-klein-4b-fp8.safetensors"
FLUX_TEXT = "qwen_3_4b.safetensors"
FLUX_VAE = "flux2-vae.safetensors"
LORA = "limbic-pixel-art.safetensors"
CUTOUT_MODEL = "birefnet.safetensors"
SFX_MODEL = "stable_audio_3_small_sfx.safetensors"
SFX_TEXT = "t5gemma_b_b_ul2.safetensors"
MUSIC_MODEL = "ace_step_1.5_turbo_aio.safetensors"
WAN_MODEL = "wan2.2_i2v_{}_noise_14B_fp8_scaled.safetensors"  # high, then low
WAN_FAST = "wan2.2_i2v_lightx2v_4steps_lora_v1_{}_noise.safetensors"
WAN_PIXEL = "wan2.2_pixel_animate.safetensors"
WAN_TEXT = "umt5_xxl_fp8_e4m3fn_scaled.safetensors"
WAN_VAE = "wan_2.1_vae.safetensors"
VOICE_NODE = "FB_Qwen3TTSVoiceDesign"
CLONE_NODE = "FB_Qwen3TTSVoiceClone"


# The only frame sizes a finished sprite or effect comes in. All are squares, and scenes are these.
SIZES = (16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512)
SCENES = ((320, 180), (427, 240), (640, 360))

# How loud every sound, spoken line and piece of music is made, in LUFS. Any higher, and short sharp ones, such as a click, clip before they get there.
LEVEL = -23.0


def fit_size(*lengths):
    """The smallest standard size these fit in."""
    return next((s for s in SIZES if s >= max(lengths)), None) or sys.exit(f"{max(lengths)} pixels is over the largest size, {SIZES[-1]}.")


# ---------------------------------------------------------------- ComfyUI API

def call(path, body=None, timeout=60, raw=None, content_type=None, method=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(BASE + path, data=data, method=method or ("POST" if data is not None else "GET"))
    if data is not None:
        req.add_header("Content-Type", content_type or "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detail = e.read()[:2000].decode(errors="replace")
        sys.exit(f"ComfyUI answered {e.code} on {path}: {detail}")
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        sys.exit(f"ComfyUI isn't reachable at {BASE} ({e}). Open ComfyUI Desktop on Windows and wait for it to load.")


def upload(path, name):
    """Put a local file in ComfyUI's input folder under name; returns the name to load it by."""
    boundary = "----assets" + os.urandom(8).hex()
    blob = Path(path).read_bytes()
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n".encode() + blob + b"\r\n",
        f'--{boundary}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n'.encode(),
        f"--{boundary}--\r\n".encode(),
    ]
    res = json.loads(call("/upload/image", raw=b"".join(parts),
                          content_type=f"multipart/form-data; boundary={boundary}"))
    return f"{res['subfolder']}/{res['name']}" if res.get("subfolder") else res["name"]


def upload_hashed(path, prefix):
    """Upload under a name made from the file's content, so the same file isn't sent twice."""
    digest = hashlib.sha1(Path(path).read_bytes()).hexdigest()[:12]
    return upload(path, f"{prefix}-{digest}{Path(path).suffix.lower()}")


def run(graph, timeout=1800):
    """Queue a workflow (API format), wait for it, and return the bytes of every file it output."""
    res = json.loads(call("/prompt", {"prompt": graph, "client_id": JOB + str(uuid.uuid4())}))
    if res.get("node_errors"):
        sys.exit(f"ComfyUI refused the workflow: {json.dumps(res['node_errors'])[:2000]}")
    pid = res["prompt_id"]
    start = time.time()
    while True:
        hist = json.loads(call(f"/history/{pid}")).get(pid)
        if hist and hist.get("status", {}).get("completed") or hist and hist.get("status", {}).get(
                "status_str") == "error":
            break
        if time.time() - start > timeout:
            sys.exit(f"ComfyUI took over {timeout}s on prompt {pid}; it may still be running (see its window).")
        time.sleep(0.5)
    status = hist.get("status", {})
    if status.get("status_str") == "error":
        for kind, msg in status.get("messages", []):
            if kind == "execution_error":
                sys.exit(f"ComfyUI failed in {msg.get('node_type')}: {msg.get('exception_message', '').strip()}")
        sys.exit(f"ComfyUI failed: {json.dumps(status)[:1500]}")
    files = []
    for out in hist.get("outputs", {}).values():
        for f in out.get("images", []) + out.get("audio", []):
            q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""),
                                        "type": f.get("type", "output")})
            files.append((f["filename"], call(f"/view?{q}", timeout=300)))
    if not files:
        sys.exit("ComfyUI finished but returned no file.")
    return files


def audio_out(graph, node_id, audio_ref, fmt):
    """Add the node that hands back audio: MP3 or Opus, or lossless FLAC."""
    if fmt == "flac":
        graph[node_id] = {"class_type": "PreviewAudio", "inputs": {"audio": audio_ref}}
    else:
        fmt_inputs = {"format": fmt, "format.quality": "V0" if fmt == "mp3" else "128k"}
        graph[node_id] = {"class_type": "SaveAudioAdvanced",
                          "inputs": {"audio": audio_ref, "filename_prefix": "assetcraft/audio", **fmt_inputs}}


# ---------------------------------------------------------------- files

def asset_folder(thing):
    """<repo>/.assets/<thing>: everything made for one character, place or object, whichever skill makes it. Git ignores it."""
    try:
        root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True,
                                            stderr=subprocess.DEVNULL).strip())
    except (subprocess.CalledProcessError, FileNotFoundError):
        sys.exit("Run this in the game's repository.")
    if subprocess.run(["git", "-C", str(root), "check-ignore", "-q", ".assets/x"]).returncode:
        exclude = Path(subprocess.check_output(["git", "-C", str(root), "rev-parse", "--git-path", "info/exclude"],
                                               text=True).strip())
        exclude = exclude if exclude.is_absolute() else root / exclude
        exclude.parent.mkdir(parents=True, exist_ok=True)
        with exclude.open("a") as f:
            f.write("/.assets/\n")
        print(f"note: added /.assets/ to {exclude} so git ignores it")
    d = root / ".assets" / thing
    d.mkdir(parents=True, exist_ok=True)
    return d


def out_dir(args):
    """The folder for --name <thing>/<what>. Leaves only <what> in args.name, for the files."""
    if not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", args.name):
        sys.exit("--name is <thing>/<what>, such as robot/smash. Use the same <thing> for everything that belongs to it.")
    thing, args.name = args.name.split("/")
    if not args.out:
        return asset_folder(thing)
    d = Path(args.out)
    d.mkdir(parents=True, exist_ok=True)
    return d


def free_name(d, stem, ext):
    p = d / f"{stem}{ext}"
    i = 2
    while p.exists():
        p = d / f"{stem}-{i}{ext}"
        i += 1
    return p


def log(d, entry):
    entry["time"] = datetime.datetime.now().isoformat(timespec="seconds")
    with (d / "prompts.jsonl").open("a") as f:
        f.write(json.dumps(entry) + "\n")


def log_made(path, entry):
    """The same for a file whose place the user chose, if it's one of those in .assets/."""
    if path.resolve().parent.parent.name == ".assets":
        log(path.parent, {"what": path.stem, **entry, "file": path.name})


def size(paths):
    n = sum(p.stat().st_size for p in paths)
    return f"{n / 1e6:.1f} MB" if n >= 1e5 else f"{n / 1e3:.1f} KB"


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


def lufs(text):
    """What --level and --to take: LUFS, or None for `off`."""
    if text == "off":
        return None
    if not -60 <= float(text) <= -5:
        raise argparse.ArgumentTypeError("it's from -60 to -5")
    return float(text)


def round16(n):
    return max(16, int(round(n / 16)) * 16)


def parse_box(s):
    try:
        x, y, w, h = (int(v) for v in s.split(","))
        return x, y, w, h
    except ValueError:
        sys.exit("--keep-box is x,y,w,h in the reference's own pixels, e.g. 300,400,420,160")


# ---------------------------------------------------------------- status

def cmd_status(args):
    from .install import summary
    print(summary(), flush=True)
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


def cmd_unload(args):
    call("/free", {"unload_models": True, "free_memory": True})
    print("asked ComfyUI to unload its models and free memory (the voice model unloads itself after each run)")


# ---------------------------------------------------------------- images

def flux_graph(prompt, w, h, seed, lora, ref_names):
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": FLUX_MODEL, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": FLUX_TEXT, "type": "flux2", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": FLUX_VAE}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["clip", 0]}},
        "neg": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos", 0]}},
        "noise": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "sampler": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "sigmas": {"class_type": "Flux2Scheduler", "inputs": {"steps": 4, "width": w, "height": h}},
        "latent": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
    }
    model = ["unet", 0]
    if lora > 0:
        g["lora"] = {"class_type": "LoraLoaderModelOnly",
                     "inputs": {"model": model, "lora_name": LORA, "strength_model": lora}}
        model = ["lora", 0]
    pos, neg = ["pos", 0], ["neg", 0]
    for i, name in enumerate(ref_names):
        g[f"ref{i}"] = {"class_type": "LoadImage", "inputs": {"image": name}}
        g[f"ref{i}s"] = {"class_type": "ImageScaleToTotalPixels",
                         "inputs": {"image": [f"ref{i}", 0], "upscale_method": "nearest-exact",
                                    "megapixels": 1.0, "resolution_steps": 1}}
        g[f"ref{i}l"] = {"class_type": "VAEEncode", "inputs": {"pixels": [f"ref{i}s", 0], "vae": ["vae", 0]}}
        g[f"ref{i}p"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": pos, "latent": [f"ref{i}l", 0]}}
        g[f"ref{i}n"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": neg, "latent": [f"ref{i}l", 0]}}
        pos, neg = [f"ref{i}p", 0], [f"ref{i}n", 0]
    g["guider"] = {"class_type": "CFGGuider", "inputs": {"model": model, "positive": pos, "negative": neg, "cfg": 1.0}}
    g["sample"] = {"class_type": "SamplerCustomAdvanced",
                   "inputs": {"noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler", 0],
                              "sigmas": ["sigmas", 0], "latent_image": ["latent", 0]}}
    g["decode"] = {"class_type": "VAEDecode", "inputs": {"samples": ["sample", 0], "vae": ["vae", 0]}}
    g["out"] = {"class_type": "PreviewImage", "inputs": {"images": ["decode", 0]}}
    return g


def cmd_image(args):
    from PIL import Image

    d = out_dir(args)
    refs = [Image.open(r).convert("RGBA") for r in args.ref]
    if args.width and args.height:
        w, h = args.width, args.height
    elif refs:
        rw, rh = refs[0].size
        scale = min(1.0, (1024 * 1024 * 1.5 / (rw * rh)) ** 0.5) if rw * rh > 1024 * 1024 * 1.5 else 1.0
        if rw * rh < 512 * 512:
            scale = (1024 * 1024 / (rw * rh)) ** 0.5
        w, h = round16(rw * scale), round16(rh * scale)
    else:
        w, h = args.width or 1024, args.height or 1024
    w, h = round16(w), round16(h)
    ref_names = [upload_hashed(r, "ref") for r in args.ref]

    keep = None
    if args.keep_box or args.keep_mask:
        if not refs:
            sys.exit("--keep-box/--keep-mask need a --ref to keep.")
        if args.keep_mask:
            keep = Image.open(args.keep_mask).convert("L").resize(refs[0].size)
        else:
            x, y, bw, bh = parse_box(args.keep_box)
            keep = Image.new("L", refs[0].size, 0)
            keep.paste(255, (x, y, x + bw, y + bh))

    paths = []
    for i in range(args.n):
        seed = args.seed + i
        _, blob = run(flux_graph(args.prompt, w, h, seed, args.lora, ref_names))[0]
        img = Image.open(io.BytesIO(blob))
        if keep is not None:
            img = keep_changes(img, refs[0], keep, args.threshold)
        p = free_name(d, f"{args.name}-s{seed}", ".png")
        img.save(p)
        paths.append(p)
        log(d, {"kind": "image", "what": args.name, "file": p.name, "prompt": args.prompt, "lora": args.lora, "seed": seed,
                "size": [w, h], "refs": args.ref, "keep_box": args.keep_box, "keep_mask": args.keep_mask,
                "model": FLUX_MODEL})
        print(p)
    if len(paths) > 1:
        print(contact_sheet(paths, d, args.name))


def keep_changes(edit, base, area, threshold):
    """Take the edit's pixels only inside the area, and only where they really changed.

    A reference edit shifts untouched colors slightly too, which shows as a box
    when pasted back; the threshold drops those small shifts.
    """
    import numpy as np
    from PIL import Image

    e = np.asarray(edit.convert("RGBA").resize(base.size, Image.LANCZOS)).astype(int)
    b = np.asarray(base).astype(int)
    changed = np.abs(e[..., :3] - b[..., :3]).max(-1) > threshold
    use = changed & (np.asarray(area) > 127)
    out = np.where(use[..., None], e, b)
    return Image.fromarray(out.astype("uint8"), "RGBA")


def contact_sheet(paths, d, name):
    from PIL import Image, ImageDraw

    thumbs = [Image.open(p).convert("RGB") for p in paths]
    tw = 480
    th = max(int(t.height * tw / t.width) for t in thumbs)
    cols = min(4, len(thumbs))
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 24)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (t, p) in enumerate(zip(thumbs, paths)):
        x, y = (i % cols) * tw, (i // cols) * (th + 24)
        sheet.paste(t.resize((tw, int(t.height * tw / t.width)), Image.LANCZOS), (x, y + 24))
        draw.text((x + 6, y + 6), p.name, fill="black")
    out = free_name(d, f"{name}-choices", ".png")
    sheet.save(out)
    return out


def cmd_cutout(args):
    for src, dst in zip(args.input, outputs_for(args.input, args.output, "-cut")):
        cut_out(src).save(dst)
        log_made(dst, {"kind": "cutout", "from": [str(src)]})
        print(dst)


def cut_out(path):
    """The image with its background made transparent by BiRefNet, with soft edges."""
    from PIL import Image

    _, blob = run({
        "image": {"class_type": "LoadImage", "inputs": {"image": upload_hashed(path, "cut")}},
        "model": {"class_type": "LoadBackgroundRemovalModel", "inputs": {"bg_removal_name": CUTOUT_MODEL}},
        "mask": {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["model", 0], "image": ["image", 0]}},
        "asimage": {"class_type": "MaskToImage", "inputs": {"mask": ["mask", 0]}},
        "out": {"class_type": "PreviewImage", "inputs": {"images": ["asimage", 0]}},
    })[0]
    img = Image.open(path).convert("RGBA")
    img.putalpha(Image.open(io.BytesIO(blob)).convert("L").resize(img.size))
    return img


def outputs_for(inputs, output, suffix):
    """Where each input's result goes: the output itself for one, a file in that folder for several."""
    if len(inputs) == 1 and Path(output).suffix:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        return [Path(output)]
    if Path(output).suffix:
        sys.exit("With several inputs, -o is a folder.")
    Path(output).mkdir(parents=True, exist_ok=True)
    outs = [Path(output) / f"{Path(i).stem}{suffix}.png" for i in inputs]
    if len(set(outs)) < len(outs):
        sys.exit("Two inputs have the same file name, so one would overwrite the other. Rename one.")
    return outs


def cmd_pixelate(args):
    """Each grid cell takes the palette color most of it has, instead of a blend of them all, so edges stay crisp.

    Several inputs share one palette and one pixel size, so a character keeps its colors from frame to frame.
    """
    import numpy as np
    from PIL import Image
    from scipy import ndimage

    if bool(args.width) == bool(args.size):
        sys.exit("Pass --size for a sprite, or -w for a whole scene.")
    if args.tall and not args.size:
        sys.exit("--tall goes with --size.")
    outs = outputs_for(args.input, args.output, f"-{args.size or args.width}")
    pictures = []
    for path in args.input:
        if args.transparent == "model":
            img = cut_out(path)
        else:
            img = Image.open(path).convert("RGBA")
            if args.transparent:
                img = key_out(img, args.transparent, args.tolerance)
        a = np.asarray(img)
        solid = a[..., 3] >= 128
        if not solid.any():
            sys.exit(f"Nothing is left of {path} once its background is gone. Try another --transparent.")
        # The outermost pixels are mixed with the background, so they don't get a say in the colors.
        sure = ndimage.binary_erosion(solid, iterations=2, border_value=1)
        pictures.append((a[..., :3], solid, sure if sure.any() else solid))

    if args.palette:
        palette = read_palette(args.palette)
    else:
        palette = pick_palette(np.concatenate([rgb[sure] for rgb, _, sure in pictures]), args.colors)

    if args.size:
        if pictures[0][1].all():
            sys.exit("A sprite needs its background gone: add --transparent model.")
        rows, cols = (np.ptp(np.nonzero(pictures[0][1].any(axis))[0]) + 1 for axis in (1, 0))
        room = args.size - 2 * (args.size // 16)
        cell = rows / args.tall if args.tall else max(rows, cols) / room
    else:
        cell = pictures[0][0].shape[1] / args.width
    for source, (rgb, solid, sure), out in zip(args.input, pictures, outs):
        h, w = solid.shape
        gw, gh = max(1, round(w / cell)), max(1, round(h / cell))
        where = (np.arange(h) * gh // h)[:, None] * gw + np.arange(w) * gw // w
        votes = np.bincount((where * len(palette) + nearest(rgb, palette)).ravel(),
                            weights=np.where(sure, 1, solid * 0.01).ravel(), minlength=gw * gh * len(palette))
        index = votes.reshape(gh, gw, -1).argmax(-1)
        share = np.bincount(where.ravel(), weights=solid.ravel(), minlength=gw * gh) / np.bincount(where.ravel())
        alpha = share.reshape(gh, gw) >= 0.5
        # A pixel on its own is dirt left from the background.
        alpha &= ndimage.convolve(alpha.astype(int), np.ones((3, 3), int), mode="constant") > 1
        small = np.dstack([palette[index] * alpha[..., None], alpha * 255]).astype("uint8")
        done = Image.fromarray(small, "RGBA")
        if args.size:
            done = on_square(done, args.size)
            gw = gh = args.size
        elif over := next((gh - y for x, y in SCENES if x == gw and 0 < gh - y <= 3), 0):
            # Pictures are multiples of 16 tall, so a 16:9 one is a little too tall.
            gh -= over
            done = done.crop((0, over // 2, gw, over // 2 + gh))
        if not args.size and (gw, gh) not in SCENES:
            print(f"note: {gw}x{gh} isn't a standard size. Sprites take --size, and scenes are", ", ".join(f"{x}x{y}" for x, y in SCENES))
        done.resize((gw * args.scale, gh * args.scale), Image.NEAREST).save(out)
        log_made(out, {"kind": "pixelate", "from": [source], "together": args.input if len(args.input) > 1 else None, "size": args.size, "tall": args.tall,
                       "width": args.width, "colors": args.colors, "palette": args.palette, "scale": args.scale, "transparent": args.transparent,
                       "tolerance": args.tolerance})
        print(out, f"{gw}x{gh}", f"{len(np.unique(index[alpha]))} colors", f"x{args.scale}" if args.scale > 1 else "")


def on_square(sprite, size):
    """Pixel for pixel on a standard square: in the middle, standing a sixteenth above the bottom, as every frame of it will."""
    sprite = sprite.crop(sprite.getbbox())
    floor = size - size // 16
    if sprite.width > size or sprite.height > floor:
        sys.exit(f"The sprite is {sprite.width}x{sprite.height}, too big for {size}x{size}. Use a bigger --size.")
    from PIL import Image
    page = Image.new("RGBA", (size, size))
    page.paste(sprite, ((size - sprite.width) // 2, floor - sprite.height))
    return page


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

    if Path(text).is_file():
        a = np.asarray(Image.open(text).convert("RGBA"))
        colors = np.unique(a[a[..., 3] > 0][:, :3], axis=0)
        if len(colors) > 256:
            sys.exit(f"{text} has {len(colors)} colors, so it isn't finished pixel art. Pixelate it first.")
        return colors
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}(,#?[0-9a-fA-F]{6})*", text):
        sys.exit("--palette is hex colors, as in #aabbcc,#ddeeff, or a pixel-art image to take them from.")
    return np.array([[int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for c in text.split(",")])


def key_out(img, color, tolerance):
    import numpy as np

    a = np.asarray(img).astype(int)
    if color == "auto":
        corners = np.array([a[0, 0, :3], a[0, -1, :3], a[-1, 0, :3], a[-1, -1, :3]])
        key, top = np.median(corners, axis=0), corners[:2].mean(0)
        far = np.sqrt(((corners - top) ** 2).sum(-1)) > tolerance
        # A layer of a background, such as hills, fills the bottom corners, so there only the top ones count.
        if far[2:].all() and not far[:2].any():
            key = top
    else:
        c = color.lstrip("#")
        key = np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)])
    dist = np.sqrt(((a[..., :3] - key) ** 2).sum(-1))
    a[..., 3] = np.where(dist <= tolerance, 0, a[..., 3])
    from PIL import Image
    return Image.fromarray(a.astype("uint8"), "RGBA")


# ---------------------------------------------------------------- audio

def made_as(args):
    """What a model's sound is fetched as: without loss when its level is still to be set, so it's only encoded once."""
    return args.format if args.level is None else "flac"


def save_audio(args, d, kind, stem, files, entry):
    from . import level
    for _, blob in files:
        p = free_name(d, stem, "." + args.format)
        if args.level is None:
            p.write_bytes(blob)
            said = ""
        else:
            said = level.save(p, blob, kind, args.level)
        secs = audio_seconds(p)
        log(d, dict(entry, kind=kind, what=re.sub(r"-s\d+$", "", stem), file=p.name, seconds=round(secs, 2) if secs else None, level=args.level))
        print(p, ", ".join(filter(None, (f"{secs:.1f}s" if secs else "", said))))


def cmd_sfx(args):
    d = out_dir(args)
    for i in range(args.n):
        seed = args.seed + i
        g = {
            "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": SFX_MODEL}},
            "clip": {"class_type": "CLIPLoader",
                     "inputs": {"clip_name": SFX_TEXT, "type": "stable_audio", "device": "default"}},
            "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": args.text, "clip": ["clip", 0]}},
            "neg": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["clip", 0]}},
            "latent": {"class_type": "EmptyLatentAudio", "inputs": {"seconds": args.duration, "batch_size": 1}},
            "sample": {"class_type": "KSampler",
                       "inputs": {"model": ["ckpt", 0], "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "lcm",
                                  "scheduler": "simple", "positive": ["pos", 0], "negative": ["neg", 0],
                                  "latent_image": ["latent", 0], "denoise": 1.0}},
            "decode": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["sample", 0], "vae": ["ckpt", 2]}},
        }
        audio_out(g, "out", ["decode", 0], made_as(args))
        save_audio(args, d, "sfx", f"{args.name}-s{seed}", run(g),
                   {"text": args.text, "seed": seed, "duration": args.duration, "model": SFX_MODEL})


def cmd_music(args):
    d = out_dir(args)
    lyrics = Path(args.lyrics).read_text() if args.lyrics and Path(args.lyrics).is_file() else args.lyrics
    for i in range(args.n):
        seed = args.seed + i
        g = {
            "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": MUSIC_MODEL}},
            "shift": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["ckpt", 0], "shift": 3.0}},
            "pos": {"class_type": "TextEncodeAceStepAudio1.5",
                    "inputs": {"clip": ["ckpt", 1], "tags": args.text, "lyrics": lyrics or "[Instrumental]",
                               "seed": seed, "bpm": args.bpm, "duration": args.duration, "timesignature": "4",
                               "language": "en", "keyscale": args.key, "generate_audio_codes": True,
                               "cfg_scale": 2.0, "temperature": 0.85, "top_p": 0.9, "top_k": 0, "min_p": 0.0}},
            "neg": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos", 0]}},
            "latent": {"class_type": "EmptyAceStep1.5LatentAudio",
                       "inputs": {"seconds": args.duration, "batch_size": 1}},
            "sample": {"class_type": "KSampler",
                       "inputs": {"model": ["shift", 0], "seed": seed, "steps": 8, "cfg": 1.0,
                                  "sampler_name": "euler", "scheduler": "simple", "positive": ["pos", 0],
                                  "negative": ["neg", 0], "latent_image": ["latent", 0], "denoise": 1.0}},
            "decode": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["sample", 0], "vae": ["ckpt", 2]}},
        }
        audio_out(g, "out", ["decode", 0], made_as(args))
        save_audio(args, d, "music", f"{args.name}-s{seed}", run(g),
                   {"text": args.text, "lyrics": lyrics, "bpm": args.bpm, "key": args.key, "seed": seed,
                    "duration": args.duration, "model": MUSIC_MODEL})


def cmd_voice(args):
    if bool(args.voice) == bool(args.profile):
        sys.exit("Give either --voice DESCRIPTION (a new voice each time) or --profile NAME (a saved voice).")
    d = out_dir(args)
    prof = find_profile(args.profile) if args.profile else None
    if prof:
        ref_name = upload_hashed(prof["audio"], "voice")
    jobs = [(line, t, args.seed + i) for line, t in enumerate(args.text, 1) for i in range(args.n)]
    for k, (line, text, seed) in enumerate(jobs):
        stem = f"{args.name}{f'-{line}' if len(args.text) > 1 else ''}-s{seed}"
        last = k == len(jobs) - 1 and not args.keep_loaded
        common = {"model_choice": "1.7B", "device": "auto", "precision": "bf16", "language": args.language,
                  "seed": seed, "attention": "auto", "unload_model_after_generate": last}
        if prof:
            g = {"ref": {"class_type": "LoadAudio", "inputs": {"audio": ref_name}},
                 "tts": {"class_type": CLONE_NODE,
                         "inputs": {"target_text": text, "ref_audio": ["ref", 0], "ref_text": prof["transcript"],
                                    "x_vector_only": False, **common}}}
            entry = {"text": text, "profile": prof["name"], "seed": seed, "model": "Qwen3-TTS-12Hz-1.7B-Base"}
        else:
            g = {"tts": {"class_type": VOICE_NODE, "inputs": {"text": text, "instruct": args.voice, **common}}}
            entry = {"text": text, "voice": args.voice, "seed": seed, "model": "Qwen3-TTS-12Hz-1.7B-VoiceDesign"}
        audio_out(g, "out", ["tts", 0], made_as(args))
        save_audio(args, d, "voice", stem, run(g), entry)


def cmd_encode(args):
    """Re-encode an audio file through ComfyUI (WSL has no ffmpeg)."""
    src = Path(args.input)
    g = {"in": {"class_type": "LoadAudio", "inputs": {"audio": upload_hashed(src, "encode")}}}
    audio_out(g, "out", ["in", 0], args.format)
    (_, blob), = run(g)
    dest = Path(args.output) if args.output else src.with_suffix("." + args.format)
    dest.write_bytes(blob)
    if made := generated_entry(src):
        log_made(dest, {**made, "what": dest.stem})
    print(dest)


# ---------------------------------------------------------------- voice profiles

def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def profiles():
    out = []
    for meta in sorted(VOICES.glob("*.json")):
        p = json.loads(meta.read_text())
        p["audio"] = str(meta.with_name(p["audio_file"]))
        out.append(p)
    return out


def find_profile(name):
    hits = [p for p in profiles() if p["name"].lower() == name.lower() or slug(p["name"]) == slug(name)]
    if not hits:
        sys.exit(f"No voice profile named {name!r} in {VOICES}. See: voice-profile list")
    return hits[0]


def generated_entry(clip, kinds=("sfx", "music", "voice")):
    """The prompts.jsonl entry that says one of our own models made this file, if any."""
    log_file = clip.parent / "prompts.jsonl"
    if not log_file.exists():
        return None
    for line in log_file.read_text().splitlines():
        e = json.loads(line)
        if e.get("file") == clip.name and e.get("kind") in kinds:
            return e
    return None


def cmd_profile_create(args):
    clip = Path(args.source)
    entry = generated_entry(clip, ("voice",))
    if entry is None and not args.consented:
        sys.exit(f"{clip} isn't in a prompts.jsonl as made by the voice model here. Only clone voices made here, "
                 "or a real person's voice they've agreed to in writing (then pass --consented).")
    transcript = args.transcript or (entry or {}).get("text")
    if not transcript:
        sys.exit("Pass --transcript: the exact words spoken in the clip.")
    if any(slug(p["name"]) == slug(args.name) for p in profiles()):
        sys.exit(f"A voice profile named {args.name!r} exists already; delete it first or pick another name.")
    secs = audio_seconds(clip)
    if secs is not None and not 1 <= secs <= 120:
        sys.exit(f"The clip is {secs:.1f}s; it must be 1-120 s, ideally 6-30 s.")
    VOICES.mkdir(parents=True, exist_ok=True)
    s = slug(args.name)
    audio_file = f"{s}{clip.suffix.lower()}"
    (VOICES / audio_file).write_bytes(clip.read_bytes())
    meta = {"name": args.name, "transcript": transcript, "audio_file": audio_file,
            "description": (entry or {}).get("voice"), "source": str(clip.resolve()),
            "consented": bool(args.consented), "created": datetime.date.today().isoformat()}
    (VOICES / f"{s}.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"saved voice profile {args.name!r} to {VOICES / audio_file}" + (f", {secs:.1f}s" if secs else ""))


def cmd_profile_list(args):
    items = profiles()
    for p in items:
        print(f"{p['name']}\t{p['audio']}\t{p.get('description') or ''}")
    if not items:
        print(f"no voice profiles in {VOICES}")


def cmd_profile_delete(args):
    prof = find_profile(args.name)
    Path(prof["audio"]).unlink(missing_ok=True)
    (VOICES / f"{slug(prof['name'])}.json").unlink(missing_ok=True)
    print("deleted voice profile", prof["name"])


# ---------------------------------------------------------------- CLI

app = command.app(__doc__)
# Each has its own module, which cli.py goes to before this app sees the line. They're here to be in the help.
GROUPS = (
    ("animate", "move a sprite with Wan, time it, touch it up and export it"),
    ("effect", "find, preview and export pixelfx's ready-made effects"),
    ("parts", "move the parts of one picture, without a GPU"),
    ("overlay", "put your own art on a character, so it moves with its animations"),
    ("backdrop", "make a background repeat sideways, and watch its layers go by"),
    ("ui", "a button's states, panels that stretch, and a shine, from one drawing"),
    ("loop", "make music or ambience repeat without a gap"),
    ("level", "say how loud sounds are, or make a copy louder or quieter"),
    ("accept", "put a finished one in the game, and keep what it's made from in the repository"),
    ("reopen", "bring an accepted one back, to change it"),
    ("clean", "clear away what's left once something is finished, here and in ComfyUI"),
    ("install", "copy the skills to your agents; also update, remove, check, agents and version"),
)
for group, what in GROUPS:
    app.command(group, help=what, rich_help_panel="More, each with its own --help", add_help_option=False)(lambda: None)
voice_profile = command.app("save, list and delete character voices")
app.add_typer(voice_profile, name="voice-profile")
Out = Annotated[str | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assets/<thing>)")]
Name = Annotated[str, typer.Option("--name", help="<thing>/<what>, such as robot/smash")]
N = Annotated[int, typer.Option("-n", help="how many to make")]
Seed = Annotated[int, typer.Option("--seed", help="first seed; the rest count up")]
Format = Annotated[Literal["mp3", "flac", "opus"], typer.Option("--format", help="mp3 plays in VS Code, and is what the games ship (default)")]
Level = Annotated[float | None, typer.Option("--level", parser=command.parser(lufs), metavar="LUFS",
                                                help=f"how loud it comes out, in LUFS (default: {LEVEL:g}, the same for every sound), or off, "
                                                     "for as loud as the model made it")]


@app.command("status", help="are the skills current, is ComfyUI up, GPU memory, are the models there")
def status():
    command.run(cmd_status, {}, cmd="status")


@app.command("unload", help="free the GPU now")
def unload():
    command.run(cmd_unload, {}, cmd="unload")


@app.command("image", help="FLUX.2 klein 4B, with the pixel-art LoRA by default")
def image(
    prompt: Annotated[str, typer.Argument(show_default=False)],
    name: Name, out: Out = None, n: N = 1, seed: Seed = 1,
    width: Annotated[int | None, typer.Option("-W", "--width")] = None,
    height: Annotated[int | None, typer.Option("-H", "--height")] = None,
    lora: Annotated[float, typer.Option("--lora", help="pixel-art LoRA strength, 0 turns it off")] = 1.0,
    ref: Annotated[list[str], typer.Option("--ref", help="reference image; repeat for image 1, image 2...")] = [],  # noqa: B006
    keep_box: Annotated[str | None, typer.Option("--keep-box", help="x,y,w,h: change only this box of the first --ref")] = None,
    keep_mask: Annotated[str | None, typer.Option("--keep-mask", help="image, white where the first --ref may change")] = None,
    threshold: Annotated[int, typer.Option("--threshold", help="with --keep-*, how much a pixel must change to be taken from the edit (0-255)")] = 40,
):
    command.run(cmd_image, locals(), cmd="image")


@app.command("cutout", help="make an image's background transparent (BiRefNet)")
def cutout(
    input: Annotated[list[str], typer.Argument(show_default=False)],
    output: Annotated[str, typer.Option("-o", "--output", help="a file, or a folder for several inputs")],
):
    command.run(cmd_cutout, locals(), cmd="cutout")


@app.command("pixelate", help="snap images to a true pixel grid; several share one palette")
def pixelate(
    input: Annotated[list[str], typer.Argument(show_default=False)],
    output: Annotated[str, typer.Option("-o", "--output", help="a file, or a folder for several inputs")],
    size: Annotated[int | None, typer.Option("--size", parser=command.one_of(SIZES), metavar="SIZE",
                                                help="for a sprite: the finished square frame, with the subject standing in its middle")] = None,
    tall: Annotated[int | None, typer.Option("--tall", help="with --size, how many pixels tall the (first) subject is (default: it fills the frame)")] = None,
    width: Annotated[int | None, typer.Option("-w", "--width", help="for a whole scene: how many pixels wide it becomes")] = None,
    colors: Annotated[int, typer.Option("--colors")] = 32,
    palette: Annotated[str | None, typer.Option("--palette", help="use these instead: comma-separated hex colors, or a finished sprite's file")] = None,
    scale: Annotated[int, typer.Option("--scale", help="enlarge the result by whole pixels")] = 1,
    transparent: Annotated[str | None, typer.Option("--transparent", help="remove the background: model (BiRefNet), auto "
                                                                          "(the corners' color) or #rrggbb")] = None,
    tolerance: Annotated[float, typer.Option("--tolerance", help="with auto or a color, the distance counted as background")] = 40,
):
    command.run(cmd_pixelate, locals(), cmd="pixelate")


@app.command("sfx", help="Stable Audio 3 Small SFX")
def sfx(
    text: Annotated[str, typer.Argument(show_default=False)],
    name: Name, out: Out = None, n: N = 1, seed: Seed = 1, format: Format = "mp3", level: Level = LEVEL,
    duration: Annotated[float, typer.Option("-d", "--duration", help="seconds, from 1 to 120")] = 2.0,
):
    command.run(cmd_sfx, locals(), cmd="sfx")


@app.command("voice", help="speech: a described voice, or a saved voice profile")
def voice(
    text: Annotated[list[str], typer.Argument(help="what to say; several lines make several files", show_default=False)],
    name: Name,
    voice: Annotated[str | None, typer.Option("--voice", help="description of the speaker (Qwen3-TTS VoiceDesign; varies per request)")] = None,
    profile: Annotated[str | None, typer.Option("--profile", help="saved voice profile name (Qwen3-TTS Base; the same voice every time)")] = None,
    language: Annotated[str, typer.Option("--language", help="English (default), Auto, or another Qwen3-TTS language")] = "English",
    keep_loaded: Annotated[bool, typer.Option("--keep-loaded", help="keep the voice model in memory after this run")] = False,
    out: Out = None, n: N = 1, seed: Seed = 1, format: Format = "mp3", level: Level = LEVEL,
):
    command.run(cmd_voice, locals(), cmd="voice")


@voice_profile.command("create", help="save a voice from a clip made by `voice --voice`")
def profile_create(
    name: Annotated[str, typer.Argument(help="character name, e.g. 'Wizard shopkeeper'", show_default=False)],
    source: Annotated[str, typer.Option("--from", help="the picked audition clip")],
    transcript: Annotated[str | None, typer.Option("--transcript", help="exact words in the clip (default: read from prompts.jsonl)")] = None,
    consented: Annotated[bool, typer.Option("--consented", help="the clip is a real person who agreed in writing to being cloned")] = False,
):
    command.run(cmd_profile_create, locals(), cmd="voice-profile", action="create")


@voice_profile.command("list")
def profile_list():
    command.run(cmd_profile_list, {}, cmd="voice-profile", action="list")


@voice_profile.command("delete")
def profile_delete(name: Annotated[str, typer.Argument(show_default=False)]):
    command.run(cmd_profile_delete, locals(), cmd="voice-profile", action="delete")


@app.command("music", help="ACE-Step 1.5 Turbo")
def music(
    text: Annotated[str, typer.Argument(help="style, instruments, mood", show_default=False)],
    name: Name, out: Out = None, n: N = 1, seed: Seed = 1, format: Format = "mp3", level: Level = LEVEL,
    duration: Annotated[float, typer.Option("-d", "--duration", help="seconds")] = 30.0,
    lyrics: Annotated[str | None, typer.Option("--lyrics", help="lyrics text or a file of them; without, it's instrumental")] = None,
    bpm: Annotated[int, typer.Option("--bpm")] = 110,
    key: Annotated[str, typer.Option("--key", help='e.g. "A minor"')] = "C major",
):
    command.run(cmd_music, locals(), cmd="music")


@app.command("encode", help="re-encode audio, e.g. a WAV or FLAC to MP3")
def encode(
    input: Annotated[str, typer.Argument(show_default=False)],
    format: Annotated[Literal["mp3", "opus", "flac"], typer.Option("--format")] = "mp3",
    output: Annotated[str | None, typer.Option("-o", "--output", help="default: the input with the new extension")] = None,
):
    command.run(cmd_encode, locals(), cmd="encode")


def main():
    command.start(app, "")
