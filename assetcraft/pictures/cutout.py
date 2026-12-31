"""Takes the background off a picture."""
import io
import sys
from pathlib import Path

from ..shared.comfyui import CUTOUT_MODEL, run_all, upload_hashed
from ..shared.files import log_made


def cut_out_all(args):
    outs = outputs_for(args.input, args.output, "-cut")
    not_over(args.input, outs)
    for src, dst, img in zip(args.input, outs, cut_out_each(args.input)):
        img.save(dst)
        log_made(dst, {"kind": "cutout", "from": [str(src)]})
        print(dst)


# docqet:implements rule:changed-picture-is-another-version
def not_over(inputs, outs):
    """Refuse to write over a picture that it reads, or one that isn't a cutout and can't be had back from it."""
    from ..game.made import logged

    read = {Path(i).resolve() for i in inputs}
    for out in outs:
        if out.resolve() in read or out.exists() and logged(out.parent).get(out.name, {}).get("kind") in ("image", "repeat"):
            sys.exit(f"{out} is a picture that cutout would write over. Give -o another name, such as {out.with_stem(out.stem + '-cut')}.")


def cut_out(path):
    """The image with its background made transparent by BiRefNet, with soft edges."""
    return next(cut_out_each([path]))


def cut_out_each(paths):
    """Each of them cut out, all queued at once."""
    from PIL import Image

    graphs = [{
        "image": {"class_type": "LoadImage", "inputs": {"image": upload_hashed(path, "cut")}},
        "model": {"class_type": "LoadBackgroundRemovalModel", "inputs": {"bg_removal_name": CUTOUT_MODEL}},
        "mask": {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["model", 0], "image": ["image", 0]}},
        "asimage": {"class_type": "MaskToImage", "inputs": {"mask": ["mask", 0]}},
        "out": {"class_type": "PreviewImage", "inputs": {"images": ["asimage", 0]}},
    } for path in paths]
    for path, files in zip(paths, run_all(graphs)):
        img = Image.open(path).convert("RGBA")
        img.putalpha(Image.open(io.BytesIO(files[0][1])).convert("L").resize(img.size))
        yield img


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
