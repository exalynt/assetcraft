"""Makes an animation with Wan, and changes it: its timing, its effects, and the game's sheet of it."""
import io
import shutil
import sys
import time

import numpy as np
from PIL import Image

from ..effects.effect import frames_of
from ..effects.own import code_of, is_own, kept_in, named
from ..pictures.pixelate import on_square
from ..shared.comfyui import run
from ..shared.files import kept_here, repo, sources_in
from ..shared.written import refuse_taken, remember
from .export import GREY, finish, game_sheet
from .pixels import clean
from .since import changed_since, look_in_doc
from .takes import animations, home, is_draft, kept_of, open_take, sprite_of, takes
from .timing import auto_plan, parse_plan
from .wan import DRAWINGS, KEEP, KINDS, LOOK, graph, video_pixels


# docqet:implements capability:animate-sprite
def make(a):
    again = a.cmd == "again"
    if again:
        old_dir, old = open_take(a.name)
        for key in ("kind", "character", "does", "facing", "size", "frames", "seed", "strong", "pieces", "drawings"):
            if getattr(a, key) is None:
                setattr(a, key, old[key])
        look = old.get("look") if a.character == old["character"] else look_in_doc(a.name.split("/")[0])
        given = bool(a.sprite)
        if given:
            sprite = sprite_of(a.sprite)
        else:
            sprite, a.sprite = Image.open(old_dir / "sprite.png").convert("RGBA"), old["sprite"]
        for said in changed_since(a.name, {"character": a.character, "sprite": a.sprite, "look": look}, None if given else sprite):
            print("note:", said, flush=True)  # before the clip is made, since that takes a while
    else:
        sprite, look = sprite_of(a.sprite, a.crop), look_in_doc(a.name.split("/")[0])
    if a.frames % 4 != 1:
        sys.exit("--frames is 25, 29 or 33 (Wan needs 4n+1).")
    if not 25 <= a.frames <= 33:
        print("note: 17 frames cut the movement short and 41 made it too smooth. 25 to 33 works.")
    sprite = on_square(sprite, a.size)
    have = takes(a.name)
    d = home(a.name) / str(have[-1] + 1 if have else 1)
    shutil.rmtree(d, ignore_errors=True)  # only ever a take that failed, since it has no settings
    (d / "raw").mkdir(parents=True)
    intro, ending = KINDS[a.kind]
    limit = (f"The complete movement, from start to finish, happens within this one short shot of {a.frames} frames, about "
             f"{a.frames / 16:.1f} seconds: it starts at once, {ending}.")
    character, does = (t.strip().rstrip(".") for t in (a.character, a.does))
    s = {"name": a.name, "kind": a.kind, "size": a.size, "fine": video_pixels(a.size), "frames": a.frames, "seed": a.seed,
         "strong": a.kind == "attack" if a.strong is None else a.strong, "pieces": a.pieces, "drawings": a.drawings or DRAWINGS[a.kind],
         "prompt": f"{LOOK} {character}, facing {a.facing}. {intro} {does}. {limit} {KEEP}",
         "sprite": a.sprite, "character": a.character, "does": a.does, "facing": a.facing, "effects": []}
    if look is not None:  # to tell later whether it has changed
        s["look"] = look
    sprite.save(d / "sprite.png")
    flat = Image.new("RGBA", sprite.size, GREY)
    flat.alpha_composite(sprite)
    side = a.size * s["fine"]
    flat.convert("RGB").resize((side, side), Image.NEAREST).save(d / "first.png")
    start = time.time()
    for i, (_, data) in enumerate(run(graph(s, d / "first.png"), timeout=1200)):
        Image.open(io.BytesIO(data)).convert("RGB").save(d / "raw" / f"{i:03}.png")
    made = time.time()
    finish(d, s, clean(d, s))
    print(f"Wan took {made - start:.0f} s at {side}x{side}, the rest {time.time() - made:.0f} s")


# docqet:implements capability:retime-animation
def retime(a):
    d, s = open_take(a.name, a.take)
    frames = np.load(d / "drawings.npy")
    if a.auto or a.drawings:
        s["drawings"] = a.drawings or s["drawings"]
        s["plan"] = auto_plan(s, frames)
    if a.keep is not None:
        s["plan"] = parse_plan(a.keep, len(frames))
    if a.drop:
        s["plan"] = [p for p in s["plan"] if p[0] not in a.drop]
        if not s["plan"]:
            sys.exit("That drops every drawing.")
    if a.speed:
        s["plan"] = [[f, max(1, round(t / a.speed))] for f, t in s["plan"]]
    finish(d, s, frames)


def fx(a):
    d, s = open_take(a.name)
    if a.clear:
        s["effects"] = []
    if a.effect:
        if a.at is None or not a.pos:
            sys.exit("An effect needs --at and --pos.")
        effect = named(a.effect)
        if is_own(effect):  # the take gets a copy of its code, and only once it has run
            code, kept = code_of(effect), d / "effects" / effect
            frames_of(effect, code=code, opts=a.opts, fps=a.fps, start=a.start, seconds=a.seconds, fade=a.fade)
            kept.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(code, kept)
        s["effects"].append({"effect": effect, "at": a.at, "pos": a.pos, "behind": a.behind, "opts": a.opts, "fps": a.fps,
                             "start": a.start, "seconds": a.seconds, "fade": a.fade})
    elif not a.clear:
        sys.exit("Name an effect, or --clear.")
    finish(d, s)
    used = kept_in(d, s["effects"]).values()
    for code in (d / "effects").rglob("*.js"):
        if code not in used:
            code.unlink()


# docqet:tradeoff tradeoff:effects-not-in-the-sheet
def sheet(a):
    """The game's file. Effects stay out of it, since the game plays them as sheets of their own."""
    if a.output.suffix != ".webp":
        sys.exit("-o is a .webp file.")
    refuse_taken([a.output], a.replace)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    game_sheet(a.name, a.output, a.output)
    remember([a.output])


def show_all():
    places = (kept_here("takes", repo()), sources_in(repo()))
    for name in sorted({f"{d.name}/{move}" for place in places for d in place.glob("*") for move in animations(d.name)}):
        now, s = open_take(name)
        state = f"take {now.name} of {len(takes(name))}" if is_draft(name) or not kept_of(name) else "published"
        print(f"{name}: {state}, {s['kind']}, {s['size']}x{s['size']}, seed {s.get('seed')}. {s.get('does')}")
