"""Goes on with a published picture from where it was left: the large picture it was made from, again, and changes to that at the same size and place.

Git has how a picture was made and not the large one, which is too big for it. The same words, seed and size draw it again, to the byte on the same
computer. What's brought back is put among the drafts under the name it had, without being a draft itself, so whatever is made from it is published
with all of its steps."""
import sys
from types import SimpleNamespace

from ..pictures.backdrop import repeating
from ..pictures.cutout import cut_out
from ..pictures.image import THRESHOLD, drawer
from ..pictures.pixelate import colors_of, cut, cut_off, gridded, pixelate_onto, placed, standing
from ..shared.comfyui import FLUX_MODEL
from ..shared.files import HOME, NAME, asset_folder, digest, free_name, is_file, log, repo
from ..shared.kept import record_at, records, source_file
from .made import logged
from .sources import originals

FILES = ("from", "refs", "keep_mask", "palette", "code")  # what names other files in a step
INSTEAD = {"animation": "assetcraft animate again, retime or touchup {}", "overlay": "assetcraft overlay {}", "sequence": "assetcraft sequence {}"}


def record_of(root, name):
    """What git has of a published picture: its record."""
    if not NAME.fullmatch(name):
        sys.exit("It's a published picture's name, <object>/<asset>, such as robot/robot.")
    object, what = name.split("/")
    if not (record := record_at(root, object, "picture", what)):
        if other := next((r["kind"] for r in records(root, object) if r["name"] == name and r["finished"]), None):
            how = INSTEAD.get(other, "make another under its name, from what `assetcraft show {}` says").format(name)
            sys.exit(f"{name} isn't a picture. To change it: {how}")
        sys.exit(f"{name} isn't published, so there's nothing to bring back. What its drafts were made from is beside them: assetcraft show {name}")
    return record


class Back:
    """The files that a published picture was made from, among the drafts again."""

    def __init__(self, root, name):
        self.root, self.name, self.record = root, name, record_of(root, name)
        self.object, self.what = name.split("/")
        self.folder = asset_folder(self.object)
        self.steps, self.files = {s["file"]: s for s in self.record.get("recipe", [])}, self.record.get("files", {})
        self.names = {}  # what each is called in the drafts, by its name in the recipe
        self.said = {}  # and how it got there

    def finished(self):
        return self.root / next(iter(self.record["finished"]))

    def here(self, name):
        """Where it still is, but for the drafts: git has the small ones, and the computer they were made on can have the large."""
        if name == self.record.get("file"):
            return self.finished()
        large = (originals(self.root, self.object, self.what), HOME / "originals" / self.root.name / self.object / self.what)
        return next((p for p in (source_file(self.root, self.record, name), *(d / name for d in large)) if is_file(p)), None)

    def bring(self, name, make=True):
        """See that it's among the drafts, with what it was made from. Without `make`, one that's gone is only in the log, for what's published next."""
        if name in self.names:
            return self.folder / self.names[name]
        step, at, sha1 = self.steps.get(name), self.here(name), self.files.get(name, {}).get("sha1")
        if not step:  # nothing says how it was made, so there's only the file itself
            if not at and make:
                sys.exit(f"{name}, which {self.name} was made from, isn't here, and nothing says how it was made. "
                         f"It may be {self.files.get(name, {}).get('only', 'gone')}.")
            return at or self.folder / name
        entry = {k: v for k, v in step.items() if k != "sha1"}
        for key in FILES:
            if value := entry.get(key):
                those = value if isinstance(value, list) else [value]
                those = [self.text(self.bring(v, make and not at)) if v in self.steps or v in self.files or self.here(v) else v for v in those]
                entry[key] = those if isinstance(value, list) else those[0]
        had = logged(self.folder).get(name)
        if (self.folder / name).is_file() and (alike(had, entry) or digest(self.folder / name) == sha1):
            self.names[name], self.said[name] = name, "it was here"
            return self.folder / name
        if had and not alike(had, entry) or (self.folder / name).exists():  # another draft has that name
            entry["file"] = self.free(name)
        to = self.folder / entry["file"]
        self.names[name] = to.name
        if at:
            as_png(at, to)
            self.said[name] = "it was here"
        elif make:
            replay(entry, self.root, to)
            self.said[name] = "the same as it was, to the byte" if digest(to) == sha1 else "drawn again"
        log(self.folder, entry | ({"sha1": sha1} if sha1 else {}) | ({"stays": digest(to)} if to.is_file() else {}))
        return to

    def free(self, name):
        stem, _, ending = name.rpartition(".")
        log_of, n = logged(self.folder), 2
        while (new := f"{stem}-{n}.{ending}") in log_of or (self.folder / new).exists():
            n += 1
        return new

    def text(self, path):
        return str(path.relative_to(self.root)) if path.is_relative_to(self.root) else str(path)

    # ---- the step that made it pixel art

    def pixelated(self):
        """That step, and the file that was finished with it: after it was touched up, when it was."""
        step = next((s for s in self.record.get("recipe", []) if s["kind"] == "pixelate"), None)
        if not step:
            return None, None
        last = step["file"]
        while after := next((s["file"] for s in self.steps.values() if s["kind"] == "touchup" and last in s["from"]), None):
            last = after
        return step, last

    def like(self):
        """What another has to have to line up with it: its settings, its place, its colors, and the large picture to compare with."""
        import numpy as np
        from PIL import Image

        step, last = self.pixelated()
        if not step:
            sys.exit(f"{self.name} wasn't made with pixelate, so there's nothing to go by. Use --size, or -w.")
        scale, pictures = step.get("scale") or 1, []
        for name in (last, step["file"]):
            path = self.here(name) or sys.exit(f"{name} isn't here, and {self.name} was made with it.")
            pictures.append(np.asarray(Image.open(path).convert("RGBA"))[::scale, ::scale])
        finished, plain = pictures
        large = self.bring(step["from"][0])
        settings = {k: step.get(k) for k in ("size", "tall", "width", "colors", "transparent", "crop")}
        settings |= {"scale": scale, "tolerance": step.get("tolerance") or 40}
        cell, at = step.get("cell"), step.get("at")
        if not cell:  # from before that was kept
            cell, at = placed_before(large, settings, plain, self.name)
        return SimpleNamespace(name=self.name, settings=settings, finished=finished, touched=(finished != plain).any(-1), before=large, cell=cell, at=at)


def alike(a, b):
    """Whether two steps are the same, wherever their files are."""
    def of(step):
        plain = {k: v for k, v in (step or {}).items() if v not in (None, [], "") and k not in ("time", "stays", "sha1", "together", "what")}
        names = {k: [str(v).rpartition("/")[2] for v in (plain[k] if isinstance(plain[k], list) else [plain[k]])] for k in FILES if k in plain}
        return plain | names
    return bool(a) and of(a) == of(b)


def as_png(source, to):
    import shutil

    from PIL import Image
    if source.suffix.lower() == to.suffix.lower():
        shutil.copyfile(source, to)
    else:
        Image.open(source).convert("RGBA").save(to)


def replay(step, root, to):
    """Do a step again."""
    def path(text):
        return root / text
    if step["kind"] == "image":
        if step.get("model") not in (None, FLUX_MODEL):
            print(f"note: {to.name} was drawn with {step['model']}, and it's {FLUX_MODEL} now, so it won't be the same")
        w, h = step["size"]
        mask = step.get("keep_mask")
        draw = drawer(step["prompt"], w, h, step["lora"], [path(r) for r in step.get("refs") or []], step.get("keep_box"), mask and path(mask),
                      step.get("threshold", THRESHOLD))
        return next(draw([step["seed"]])).save(to)
    if step["kind"] == "cutout":
        return cut_out(path(step["from"][0])).save(to)
    if step["kind"] == "repeat":
        return repeating(path(step["from"][0]))[0].save(to)
    sys.exit(f"{to.name} isn't here, and it was made by {step['kind']}, which can't be done again from here. `assetcraft show` has its settings.")


def placed_before(large, settings, plain, name):
    """How large its cells are and where it stands, worked out from the large picture, for one that was published before that was kept."""
    from ..pictures.pixelate import cell_of

    picture = cut(large, settings["transparent"], settings["tolerance"], settings["crop"])
    seated = cut_off(picture, settings["crop"])
    cell = cell_of(picture, settings["size"], settings["tall"], settings["width"], seated)
    small = gridded(picture, cell, colors_of(plain))
    at = standing(small, settings["size"], seated) if settings["size"] else None
    again = placed(small, settings["size"], at)
    if again.shape != plain.shape or ((again[..., 3] > 0) != (plain[..., 3] > 0)).sum() > 0.05 * (plain[..., 3] > 0).sum():
        sys.exit(f"{large.name} doesn't come out as {name} did, so what's drawn from it can't be put in its place. It can have been drawn by another "
                 "ComfyUI, or pixelated together with others. Without --like, it's pixelated by itself.")
    return cell, at


# ---------------------------------------------------------------- the commands

# docqet:implements capability:change-published-asset rule:published-asset-can-be-remade
def remake(a):
    """The large picture that a published one was made from, to change a part of it."""
    from PIL import Image

    root = repo()
    back = Back(root, a.name)
    if (back.record.get("recipe") or [{}])[0].get("kind") == "drawn":
        return print(f"{a.name} was drawn by code. To change it: assetcraft draw {a.name}, which puts its code back among the drafts")
    step, _ = back.pixelated()
    if not step:
        return print(f"{back.finished().relative_to(root)} was published as it was drawn, so that's the one to change, with --ref")
    name = step["from"][0]
    large = back.bring(name)
    print(large.relative_to(root), "x".join(map(str, Image.open(large).size)) + ",", back.said[name])
    like = back.like()  # which says so when it isn't as it was
    if back.said[name] == "drawn again":
        picture = cut(large, like.settings["transparent"], like.settings["tolerance"], like.settings["crop"])
        small = placed(gridded(picture, like.cell, colors_of(like.finished)), like.settings["size"], like.at)
        off, all = int((small != like.finished).any(-1)[~like.touched].sum()), int((like.finished[..., 3] > 0).sum())
        print(f"  not to the byte, since another ComfyUI, GPU or model draws a little differently. As pixel art, {off} of {all} "
              "pixels are. Look at it before you go on. --like keeps the published pixels wherever the change isn't")
    if touched := int(like.touched.sum()):
        print(f"  {touched} pixels of {a.name} were touched up by hand, and aren't in this one. --like keeps those too")
    print(f'to change a part of it: assetcraft image "Change ... to .... Keep the rest the same" --name {a.name}-edit '
          f"--ref {large.relative_to(root)} --keep-box x,y,w,h -n 3")
    if back.steps[back.record["file"]]["kind"] in ("pixelate", "touchup"):
        return print(f"and then all of those: assetcraft pixelate <each of them> -o .assetcraft/drafts/{back.name}.png --like {back.name}")
    last = back.steps[back.record["file"]]
    print(f"then the drawing: assetcraft pixelate <the one that's right> -o .assetcraft/drafts/{back.object}/{step['file']} --like {back.name}")
    print(f"and from that, {back.name} as before, by {last['kind']}: `assetcraft show {back.name}` has its settings")


# docqet:implements rule:partial-change-keeps-the-rest
def pixelate_like(a):
    """Pixelate changed versions of a published one's large picture, to line up with it."""
    pixelate_onto(a, Back(repo(), a.like).like())


def reopened(root, name):
    """A published picture among the drafts, for its pixels to be changed there, with all that says how it was made."""
    back = Back(root, name)
    if not back.record.get("file") or back.record["file"] not in back.steps:
        to = free_name(back.folder, back.what, ".png")
        as_png(back.finished(), to)
        log(back.folder, {"kind": "added", "what": back.what, "file": to.name, "stays": digest(to)})
        return to
    return back.bring(back.record["file"], make=False)
