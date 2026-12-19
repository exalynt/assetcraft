"""Pictures from FLUX.2, new or edited from others."""
import io
import sys

from ..shared.comfyui import FLUX_MODEL, FLUX_TEXT, FLUX_VAE, LORA, run, upload_hashed
from ..shared.files import free_name, log, out_dir


def round16(n):
    return max(16, int(round(n / 16)) * 16)


def parse_box(s):
    try:
        x, y, w, h = (int(v) for v in s.split(","))
        return x, y, w, h
    except ValueError:
        sys.exit("--keep-box is x,y,w,h in the reference's own pixels, e.g. 300,400,420,160")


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


def make_images(args):
    from PIL import Image

    d, args.name = out_dir(args.name, args.out)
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
