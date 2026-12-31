"""Pictures from FLUX.2, new or edited from others."""
import io
import sys

from ..shared.comfyui import FLUX_MODEL, FLUX_TEXT, FLUX_VAE, LORA, run_all, upload_hashed
from ..shared.files import free_name, log, out_dir

THRESHOLD = 40  # how much a pixel has to change to be taken from an edit, with --keep-box or --keep-mask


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


# docqet:implements capability:draw-picture rule:same-request-same-art
def drawer(prompt, w, h, lora, refs, keep_box=None, keep_mask=None, threshold=THRESHOLD):
    """What draws it for each seed it's given, all queued at once. The same words, size, seed and references make the same picture again,
    which `assetcraft remake` counts on."""
    from PIL import Image

    names, base, keep = [upload_hashed(r, "ref") for r in refs], None, None
    if keep_box or keep_mask:
        if not refs:
            sys.exit("--keep-box/--keep-mask need a --ref to keep.")
        base = Image.open(refs[0]).convert("RGBA")
        if keep_mask:
            keep = Image.open(keep_mask).convert("L").resize(base.size)
        else:
            x, y, bw, bh = parse_box(keep_box)
            keep = Image.new("L", base.size, 0)
            keep.paste(255, (x, y, x + bw, y + bh))

    def draw(seeds):
        for files in run_all(flux_graph(prompt, w, h, seed, lora, names) for seed in seeds):
            img = Image.open(io.BytesIO(files[0][1]))
            yield img if keep is None else keep_changes(img, base, keep, threshold)
    return draw


def make_images(args):
    from PIL import Image

    d, args.name = out_dir(args.name, args.out)
    refs = [Image.open(r) for r in args.ref]
    if args.width and args.height:
        w, h = args.width, args.height
    elif refs:
        rw, rh = refs[0].size
        scale = min(1.0, (1024 * 1024 * 1.5 / (rw * rh)) ** 0.5) if rw * rh > 1024 * 1024 * 1.5 else 1.0
        if rw * rh < 512 * 512:
            scale = (1024 * 1024 / (rw * rh)) ** 0.5
        if args.width or args.height:  # the other side goes by the reference's shape
            scale = args.width / rw if args.width else args.height / rh
        w, h = args.width or round16(rw * scale), args.height or round16(rh * scale)
    else:
        w, h = args.width or 1024, args.height or 1024
    w, h = round16(w), round16(h)
    draw = drawer(args.prompt, w, h, args.lora, args.ref, args.keep_box, args.keep_mask, args.threshold)

    paths, seeds = [], [args.seed + i for i in range(args.n)]
    for seed, img in zip(seeds, draw(seeds)):
        p = free_name(d, f"{args.name}-s{seed}", ".png")
        img.save(p)
        paths.append(p)
        log(d, {"kind": "image", "what": args.name, "file": p.name, "prompt": args.prompt, "lora": args.lora, "seed": seed,
                "size": [w, h], "refs": args.ref, "keep_box": args.keep_box, "keep_mask": args.keep_mask,
                "threshold": args.threshold, "model": FLUX_MODEL})
        print(p)
    if len(paths) > 1:
        print(contact_sheet(paths, d, args.name))


# docqet:implements capability:redraw-part-of-picture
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
