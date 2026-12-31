"""Keeps the finished file of an asset, with what it's made from, for git to have, exports it, and deletes its other versions."""
import datetime
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml
from PIL import Image

from ..animation import overlays, sequence
from ..animation import takes as clips
from ..animation.export import game_sheet
from ..animation.takes import same_take, save_animation, sprite_of
from ..effects.effect import write_sheet
from ..effects.own import is_own
from ..shared.destinations import destinations
from ..shared.docs import list_in_doc, read
from ..shared.files import digest, drafts_in, in_words, kept_here, portable, size
from ..shared.kept import added, copies, home_of, put, record_at, record_file, records, sources_of, write_record
from ..sound.voices import keep_for, say_voice
from .clean import files_of, remove, show
from .export import Taken, Wrong, copy_out, exports_of, finished_name, plan, replaceable, to_others, waiting, with_place
from .made import SOUNDS, find, items, logged, type_of
from .sources import Keeper, originals, save_sequence

DRAWN = ("pixelate", "cutout", "touchup", "repeat", "ui", "cut", "recolor")  # the steps from one picture to the next
MOST = 1_000_000  # bytes of sources for one asset, without --big


def stage(root, item, name, a, here, large, made, before):
    """Make the finished files in `made`, and the sources in `here` and `large`. Returns what to record, and each finished file by its name."""
    folder = drafts_in(root) / item.object

    def new(file):
        """Where to make one, and what to say of where it's going to be."""
        return made / file, finished_name(root, item.object, file)

    if item.kind == "animation":
        game_sheet(f"{item.object}/{item.what}", *new(f"{name}.webp"))
        save_animation(root, f"{item.object}/{item.what}", here)
        return {}, {f"{name}.webp": made / f"{name}.webp"}

    if item.kind == "overlay":
        work = kept_here("overlays", root) / item.object / item.what
        o = json.loads((work / "settings.json").read_text())
        on = overlays.made_for(item.object, o)
        if not (work / "made.json").is_file() or json.loads((work / "made.json").read_text()) != on:
            sys.exit(f"{item} was made before {o.get('on') or 'its animations'} last changed. Run `assetcraft overlay {item.object}`, and look at it again.")
        here.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(work / "made.json", here / "made.json")
        for n, _ in enumerate(o["art"]):
            shutil.copyfile(work / f"art-{n}.png", here / f"art-{n}.png")
        (here / "settings.json").write_text(json.dumps({**o, "art": [f"art-{n}.png" for n, _ in enumerate(o["art"])]}, indent=1) + "\n")
        out = ({f"{name}.json": folder / f"{item.object}-{name}.json"} if o["kind"] == "point" else
               {f"{m}-{name}.webp": folder / f"{m}-{name}-sheet.webp" for m in on})
        for path in out.values():
            if not path.exists():
                sys.exit(f"{path.name} isn't there. Run `assetcraft overlay {item.object}`, and look at it again.")
        return {}, out

    if item.kind == "sequence":
        entry = logged(folder)[f"{item.what}.webp"]
        file, sheet = Path(entry.get("sequence", folder / f"{item.what}.yaml")), folder / f"{item.what}-sheet.webp"
        if not file.is_file() or not sheet.is_file():
            sys.exit(f"{file if sheet.is_file() else sheet} is gone, so {item} can't be published.")
        if entry.get("parts") != sequence.parts_of(file, yaml.safe_load(file.read_text())):
            sys.exit(f"It has changed since its sheet was made. Run `assetcraft sequence {portable(root, str(file))}`, and look at it again.")
        return {"animations": save_sequence(root, item, file, here), "sheet": entry.get("sheet"), "over": entry.get("over")}, {f"{name}.webp": sheet}

    keeper = Keeper(root, folder, here, large)
    entry = logged(folder).get(item.path.name)
    if item.kind == "effect":
        how, side = {k: entry.get(k) for k in ("opts", "fps", "start", "seconds", "fade", "on")}, a.size or before.get("size")
        if how["on"]:
            here.mkdir(parents=True, exist_ok=True)
            # A frame of an animation is kept as a picture, since the animation can change.
            sprite = sprite_of(str(keeper.open(how["on"]) or how["on"]))
            sprite = sprite.crop(sprite.getbbox())
            # With a clear edge, or a square one would look like a picture whose background is still there.
            sprite.crop((-1, -1, sprite.width + 1, sprite.height + 1)).save(here / "sprite.png")
            how["on"], keeper.files = str(here / "sprite.png"), {"sprite.png": {"sha1": digest(here / "sprite.png")}}
        own = {}
        if is_own(entry["effect"]):
            if not (code := folder / entry["code"]).is_file():
                sys.exit(f"The code {item.path.name} was made with is gone. Preview it again, and publish that one.")
            own = {"code": Path(entry["effect"]).name}
            here.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(code, here / own["code"])
            keeper.files = {**keeper.files, own["code"]: {"sha1": digest(code)}}
        facts = write_sheet(entry["effect"], *new(f"{name}.webp"), code=here / own["code"] if own else None, size=side, **how)
        step = {k: v for k, v in entry.items() if k != "time"} | {"on": "sprite.png" if how["on"] else None, "sheet": facts} | own
        return {"file": item.path.name, "size": side, "recipe": [step], "files": keeper.files}, {f"{name}.webp": made / f"{name}.webp"}

    steps = keeper.recipe(item.path.name)
    if not steps:
        print(f"note: nothing says how {item.path.name} was made, so it can be put back, and not made again")
    # The finished file is the sound or the picture itself, so there's no second copy among what it's made from.
    finished, suffix = item.path, item.path.suffix.lower()
    if item.kind not in SOUNDS and (suffix := picture_suffix(a.to, before, item.path.name)) != item.path.suffix:
        finished = made / f"{name}{suffix}"
        Image.open(item.path).save(finished, **({"lossless": True, "method": 6, "exact": True} if suffix == ".webp" else {}))
    return {"file": item.path.name, "recipe": steps, "files": keeper.files}, {f"{name}{suffix}": finished}


def picture_suffix(to, before, own):
    """A picture is a .png or a .webp: what --to asks for, or else what it was before, or what the draft is."""
    asked = [Path(text).suffix.lower() for text in (to or "", *before.get("finished", {}), own)]
    return next((s for s in asked if s in (".png", ".webp")), ".png")


# docqet:implements capability:publish-asset rule:published-asset-can-be-remade
def publish(root, a):
    item = find(root, a.what, a.kind)
    name = a.name or item.what
    if not re.fullmatch(r"[a-z0-9-]+", name):
        sys.exit("--as is one short name, such as growl-low.")
    if a.name and item.kind in ("animation", "overlay", "sequence"):
        sys.exit(f"--as is for a picture, an effect or a sound. Make this {item.kind} under the other name.")
    before = record_at(root, item.object, item.kind, name) or {}
    if a.size and item.kind != "effect":
        sys.exit("--size is only for an effect.")
    with tempfile.TemporaryDirectory() as tmp:
        here, large, made = (Path(tmp) / n for n in ("here", "large", "made"))
        for d in (here, large, made):
            d.mkdir()
        extra, new = stage(root, item, name, a, here, large, made, before)
        finished = {finished_name(root, item.object, file): path for file, path in new.items()}
        had, others = before.get("finished", {}), [r for r in records(root) if (r["kind"], r["name"]) != (item.kind, f"{item.object}/{name}")]
        for path in finished:
            if other := next((r for r in others if path in r["finished"]), None):
                sys.exit(f"{path} is {other['kind']} {other['name']}. Give this one another name, or that one.")
            if not replaceable(root, path, finished[path], had.get(path)):
                sys.exit(f"{path} was changed by hand, and git doesn't have it as it is now, so publishing would lose it. Commit it first.")
        # A sequence can only be made again with the animations it plays.
        also, today = [], datetime.date.today().isoformat()
        for played in extra.get("animations", []):
            object, what = played.split("/")
            kept = home_of(root, object, "animation", what)
            if not kept.exists():
                save_animation(root, played, Path(tmp) / f"also{len(also)}")
                also.append(({"name": played, "kind": "animation", "published": today, "finished": {}}, Path(tmp) / f"also{len(also)}"))
            elif not same_take(clips.open_take(played)[0], kept):
                sys.exit(f"The sequence plays {played} as it is now, which isn't the published version. Publish that first.")
        record = {"name": f"{item.object}/{name}", "kind": item.kind, "published": today, "from": item.what,
                  "finished": {path: digest(file) for path, file in finished.items()}, **{k: v for k, v in extra.items() if v},
                  **{k: before[k] for k in ("to", "exported") if k in before}}
        docs, to = read(root), {}
        if not a.no_export:
            try:
                record = with_place(root, docs, record, a.to) if a.to else record
                to = plan(root, docs, record, others, finished)
            except Wrong as e:
                # Until it's published, exporting it would put the version from before there.
                there = f" --to {shlex.quote(a.to)}" if a.to else ""
                then = f". If the user would rather lose that file, then run: assetcraft export {record['name']}{there} --replace"
                sys.exit(f"{e}.\nNothing was published. To publish it without that: --no-export{then if isinstance(e, Taken) else ''}")
        new_here = sum(added(root, r, folder) for r, folder in ((record, here), *also))
        kept = [p for folder in (here, *(folder for _, folder in also)) for p in folder.rglob("*") if p.is_file()]
        if new_here > MOST and not a.big:
            sys.exit(f"What it's made from is {in_words(new_here)}, which git would keep for good:\n  " +
                     "\n  ".join(f"{p.name}, {size([p])}" for p in sorted(kept, key=lambda p: -p.stat().st_size)[:8]) +
                     "\nNothing was published. Ask the user, then add --big if that's fine.")
        for path, file in finished.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, root / path)
            print("published:", path, size([root / path]))
        for path in had:
            if path not in finished and (root / path).is_file() and digest(root / path) == had[path]:
                (root / path).unlink()  # it had another ending, or an animation that's gone
        put(root, (record, here), *also)
        for played, _ in also:
            print(f"{played['name']}, which it plays, isn't published itself, so what it's made from is kept for the sequence")
        mine = originals(root, item.object, name)
        shutil.rmtree(mine, ignore_errors=True)  # of the version published before
        if any(large.iterdir()):
            mine.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(large, mine)
            print(f"too large for the repository, so kept on this computer only: {', '.join(p.name for p in mine.iterdir())}, {size(list(mine.iterdir()))}")
    print(f"made from: {sources_of(root, record).relative_to(root)}, {in_words(new_here)}")
    say_exported(root, docs, record, to, a)
    if subprocess.run(["git", "-C", str(root), "check-ignore", "-q", str(record_file(root, item.object, item.kind, name))]).returncode == 0:
        print("WARNING: git ignores .assetcraft/, so this won't be committed. Take it out of the repository's .gitignore.")
    kind = type_of(root, item)
    going = [item.path] if name != item.what else [*files_of(root, item.object, item.kind, item.what), *drawn_for(root, item, record)]
    # Code that was changed since the picked one was made isn't a version of it, but the start of another.
    going = [p for p in going if p.suffix != ".js" or any(digest(p) == digest(q) for q in sources_of(root, record).rglob("*.js"))]
    # docqet:tradeoff tradeoff:other-versions-go-at-once
    gone, stay, room = remove(root, going)
    list_in_doc(root, item.object, name, kind)
    if item.kind == "voice":
        keep_for(root, record["recipe"], record["name"])
        say_voice(root, item.object, record["recipe"])
    if item.kind == "picture" and (old := overlays.on_another(item.object, name)):
        print(f"for {name} as it was before: {', '.join(old)}. Run `assetcraft overlay {item.object}`, and publish what it makes")
    print(f"cleared away: {show(root, gone)}, {room}")
    print("to share it: commit .assetcraft/" + (", with what's in the project," if to else "") + " and push")
    if stay:
        print(f"still here, since another draft is made from it: {show(root, stay)}")
    if item.kind == "sequence" and (glow := next((i for i in items(root, item.object) if i.kind == "sequence" and i.what == f"{item.what}-glow"), None)):
        print(f"what glows over it is a draft still: assetcraft publish {glow.object}/{glow.what}")
    if name != item.what and (left := [i.path for i in items(root, item.object) if (i.kind, i.what) == (item.kind, item.what) and i.path]):
        print(f"still here, since this one has a name of its own: {show(root, left)}. `assetcraft clean {item.object}/{item.what} --yes` deletes them")


def say_exported(root, docs, record, to, a):
    """Copy it to where the project loads it, unless that's not wanted or nothing says where."""
    if to:
        old = [p for p in copies(record) if p not in to and (root / p).is_file()]
        try:
            copy_out(root, record, to)
            write_record(root, record)
            print("in the project:", ", ".join(to))
        except Wrong as e:
            old = []
            print(f"NOT in the project: {e}. To copy it there: assetcraft export {record['name']}")
        if old:
            print(f"still at {', '.join(old)} too, from before. `assetcraft export {record['name']} --yes` deletes that")
    elif a.no_export and any(says != "same" for says in exports_of(root, docs, record)["to"].values()):
        print(f"not exported, so the project doesn't have this one. `assetcraft export {record['name']}` copies it there")
    elif not a.no_export and (why := waiting(docs, record)):
        print(f"not in the project yet: {why}")
    elif not a.no_export and len(destinations(docs)) == 1:
        print(f"the project has no copy, since nothing says where it loads it from. `assetcraft export {record['name']} --to <file>` makes one, "
              "and `export` in .assetcraft/project.md says it for all")
    if not a.no_export:
        to_others(root, docs, record)


def drawn_for(root, item, record):
    """The pictures it was drawn from, with their other versions: those no doc has as an asset, and no model's finished ones but its own."""
    if not item.path:
        return []
    log_of, doc = logged(drafts_in(root) / item.object), read(root).object(item.object)
    listed = {e["id"] for e in doc.assets} if doc else set()
    drawn = {Path(f).name for step in record.get("recipe", []) if step["kind"] in DRAWN for f in step["from"]}
    rough = {(i.kind, i.what) for i in items(root, item.object) if i.path and i.path.name in drawn and i.what not in listed
             and (log_of.get(i.path.name, {}).get("kind") in ("image", "cutout", "repeat") or i.what.startswith(f"{item.what}-"))}
    return [p for kind, what in rough for p in files_of(root, item.object, kind, what)]
