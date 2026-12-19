"""Deletes what's left of a finished thing, here and in ComfyUI, and only what assetcraft made."""
import datetime
import filecmp
import json
import re
import shutil
import subprocess
import sys
import urllib.parse

from ..shared.comfyui import JOB, call
from ..shared.files import HOME, repo, size
from .made import drop_codes, items
from .sources import save_plan, waiting

KEPT = ("takes", "overlays", "originals")
# The names `upload_hashed` gives. `encode` is from an older assetcraft.
SENT = re.compile(r"(ref|cut|motion|voice|encode)-[0-9a-f]{12}\.\w+")


def files_in(folder):
    return sorted(p for p in folder.rglob("*") if p.is_file())


# ---------------------------------------------------------------- what was made for one thing

def kept_for(root, thing):
    """The folders with its clips, its overlays and the large pictures it was drawn from."""
    return [d for kind in KEPT if (d := HOME / kind / root.name / thing).is_dir()]


def things(root):
    places = [root / ".assets", *(HOME / kind / root.name for kind in KEPT)]
    return sorted({d.name for place in places if place.is_dir() for d in place.iterdir() if d.is_dir() and not d.is_symlink()})


def game_files(root):
    """The repository's own files, by size. What assetcraft keeps of them isn't the game's."""
    names = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, text=True, check=True).stdout
    found = {}
    for path in (root / name for name in names.split("\0") if name and not name.startswith((".assets/", ".assetcraft/"))):
        if path.is_file():
            found.setdefault(path.stat().st_size, []).append(path)
    return found


def in_game(path, game):
    """The game's own copy of this file, if it has one."""
    return next((g for g in game.get(path.stat().st_size, []) if filecmp.cmp(path, g, shallow=False)), None)


def clean_thing(root, thing, game, takes, yes):
    folder = root / ".assets" / thing
    files = files_in(folder)
    print(f"{thing}: {len(files)} files, {size(files)}, in {folder}")
    for path in files:
        copy = in_game(path, game)
        print(f"  {path.relative_to(folder)}" + (f" (the game has it: {copy.relative_to(root)})" if copy else ""))
    # `effect preview` names its page of stills after the preview.
    gone = [folder, *(p for f in files if (p := HOME / "previews" / f"{thing}-{f.stem}-frames.png").is_file())]
    kept = kept_for(root, thing)
    for d in kept:
        print(f"  {d}, {size(files_in(d))}" + ("" if takes else ": stays, so it can still be changed. --takes deletes it too"))
    if left := waiting(root, thing):
        print("  NOT ACCEPTED, so gone for good" + ("" if takes else ", but for the clips of an animation") + ": " + ", ".join(" ".join(k) for k in left))
    if not yes:
        return
    save_plan(root, thing)
    for path in gone + (kept if takes else []):
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
    print(f"deleted {thing}")


def clean_one(root, name, kind, takes, yes):
    """One animation, picture or sound of a thing, whichever versions there are. What's accepted stays in the game and in .assetcraft/."""
    thing, what = name.split("/")
    hits = [i for i in items(root, thing) if i.what == what and kind in (None, i.kind)]
    kinds = sorted({i.kind for i in hits})
    if not hits:
        sys.exit(f"There's no {name} here. `assetcraft accept` lists what there is.")
    if len(kinds) > 1:
        sys.exit(f"{name} is {' and '.join(kinds)}. Say which with --kind.")
    if kinds == ["overlay"]:
        sys.exit(f"To drop an overlay: assetcraft overlay {name} --remove")
    gone = [i.path for i in hits if i.path]
    print(f"{kinds[0]} {name}: {len(gone)} files, {size(gone)}")
    for path in gone:
        print(f"  {path.relative_to(root)}")
    clips = HOME / "takes" / root.name / thing / what
    if kinds == ["animation"]:
        print(f"  {clips}, {size(files_in(clips))}" + ("" if takes else ": stays, so it can still be changed. --takes deletes it too"))
    if yes:
        for path in gone:
            path.unlink()
        drop_codes(root / ".assets" / thing)
        if takes and kinds == ["animation"]:
            shutil.rmtree(clips)
        print(f"deleted {name}")


# ---------------------------------------------------------------- what ComfyUI keeps

def comfy_records(kind):
    """Every file ComfyUI knows of in its input, output or temp folder. A file sent twice has two records."""
    records, after = [], ""
    while after is not None:
        query = {"tags_all": kind, "limit": 500, "sort": "created_at"} | ({"after": after} if after else {})
        page = json.loads(call(f"/api/assets?{urllib.parse.urlencode(query)}"))
        records += page["assets"]
        after = page.get("next_cursor")
    return records


def comfy_leftovers():
    """What assetcraft left in ComfyUI: its jobs, the records of its files, how many are others', and how many an older assetcraft put to stay."""
    jobs = {job for job, entry in json.loads(call("/history")).items() if str(entry["prompt"][3].get("client_id", "")).startswith(JOB)}
    temp = comfy_records("temp")
    ours = [r for r in temp if SENT.fullmatch(r["name"]) or r.get("job_id") in jobs]
    old = {r["name"] for r in comfy_records("input") if SENT.fullmatch(r["name"]) and "temp" not in r["tags"]}  # what's sent to temp has both tags
    old |= {r["loader_path"] for r in comfy_records("output") if r.get("loader_path", "").startswith("assetcraft/")}
    return jobs, ours, len(temp) - len(ours), len(old)


def comfy_summary(jobs, ours, others, old):
    total = sum({r["name"]: r.get("size") or 0 for r in ours}.values())  # a file sent twice has two records
    return (f"ComfyUI: {len({r['name'] for r in ours})} temporary files of assetcraft's, {total / 1e6:.1f} MB, and {len(jobs)} of its jobs in the history"
            + (f". {others} other temporary files stay" if others else "")
            + (f"\n  {old} files from an older assetcraft are in its input and output/assetcraft folders. Delete those there" if old else ""))


def clean_comfyui(yes):
    """Only by its API, since it can be on any computer. The files are in its temp folder, which it empties itself."""
    if yes:
        queue = json.loads(call("/queue"))
        if queue.get("queue_running") or queue.get("queue_pending"):
            sys.exit("ComfyUI is still making something, which may need these files. Run this again when it's done.")
    jobs, ours, others, old = comfy_leftovers()
    print(comfy_summary(jobs, ours, others, old))
    if not yes:
        return
    for record in ours:
        call(f"/api/assets/{record['id']}", method="DELETE")
    if jobs:
        call("/history", {"delete": sorted(jobs)})
    print("took them off ComfyUI's lists. The files themselves go when it next starts")


# ---------------------------------------------------------------- everything there is

def show_all(root):
    game = game_files(root)
    for thing in things(root):
        files = files_in(root / ".assets" / thing)
        kept = [f for d in kept_for(root, thing) for f in files_in(d)]
        line = f"{thing}: {len(files)} files, {size(files)}"
        if files:
            last = datetime.date.fromtimestamp(max(f.stat().st_mtime for f in files))
            line += f", last changed {last}, {sum(in_game(f, game) is not None for f in files)} of them also in the game"
        print(line + (f". Clips, overlays and large pictures, {size(kept)}" if kept else ""))
    if not things(root):
        print(f"Nothing made for {root.name} is left.")
    try:
        print(comfy_summary(*comfy_leftovers()))
    except SystemExit as e:  # the rest can be cleaned without it
        print(e)
    print("\nTo see what would go: assetcraft clean <thing>, or assetcraft clean --comfyui. With --yes, it goes.")


def clean_all(a):
    if not a.thing and not a.comfyui:
        return show_all(repo())
    if a.thing:
        root = repo()
        have = things(root)
        one = [t for t in a.thing if re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", t)]
        for name in one:
            clean_one(root, name, a.kind, a.takes, a.yes)
        a.thing = [t for t in a.thing if t not in one]
        if unknown := [t for t in a.thing if t not in have]:
            sys.exit(f"There's no {', '.join(unknown)} here. There is: {', '.join(have) or 'nothing'}.")
        game = game_files(root)
        for thing in dict.fromkeys(a.thing):
            clean_thing(root, thing, game, a.takes, a.yes)
    if a.comfyui:
        clean_comfyui(a.yes)
    if not a.yes:
        print("\nNothing was deleted. Accept what's to be kept, then run it again with --yes.")
