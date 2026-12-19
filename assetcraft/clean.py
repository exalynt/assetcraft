"""Clears away what's left once something is finished. It only lists what would go, until it's run again with --yes.

  <thing>      .assets/<thing>/ in this repository: every version, preview, sheet and sound made for it
  --takes      with a <thing>, also its clips and overlays in ~/.local/share/assetcraft. After that its animations can't be changed, only made again
  --comfyui    the copies ComfyUI keeps of what assetcraft sent it and got back, for every repository, and those jobs in its history

Without any of these, it lists what there is. Saved voices, the models, the game's own files and what others made in ComfyUI are never touched.
"""
import argparse
import datetime
import filecmp
import functools
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path, PureWindowsPath

from .assets import HOME, JOB, call

KEPT = ("takes", "overlays")
# The names `upload_hashed` gives. Anything else in ComfyUI's input folder is someone else's.
SENT = re.compile(r"(ref|cut|motion|voice|encode)-[0-9a-f]{12}\.\w+")


def size(paths):
    n = sum(p.stat().st_size for p in paths)
    return f"{n / 1e6:.1f} MB" if n >= 1e5 else f"{n / 1e3:.1f} KB"


def files_in(folder):
    return sorted(p for p in folder.rglob("*") if p.is_file())


# ---------------------------------------------------------------- what was made for one thing

def repo():
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(r.stdout.strip()) if r.returncode == 0 else sys.exit("Run this in the game's repository.")


def kept_for(root, thing):
    """The folders with its clips and its overlays."""
    return [d for kind in KEPT if (d := HOME / kind / root.name / thing).is_dir()]


def things(root):
    places = [root / ".assets", *(HOME / kind / root.name for kind in KEPT)]
    return sorted({d.name for place in places if place.is_dir() for d in place.iterdir() if d.is_dir() and not d.is_symlink()})


def game_files(root):
    """The repository's own files, by size. Git ignores .assets, so none of those are among them."""
    names = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, text=True, check=True).stdout
    found = {}
    for path in (root / name for name in names.split("\0") if name and not name.startswith(".assets/")):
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
        print(f"  {d}, {size(files_in(d))}" + ("" if takes else ": stays, so its animations can still be changed. --takes deletes it too"))
    if not yes:
        return
    for path in gone + (kept if takes else []):
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
    print(f"deleted {thing}")


# ---------------------------------------------------------------- what ComfyUI keeps

@functools.cache
def local_folder(folder):
    """A folder as ComfyUI names it, as it's reached from here: from WSL, C:\\ is /mnt/c."""
    if PureWindowsPath(folder).drive:
        folder = subprocess.run(["wslpath", "-u", folder], capture_output=True, text=True, check=True).stdout.strip()
    if not Path(folder).is_dir():
        sys.exit(f"ComfyUI's folder {folder} can't be reached from here, so nothing more was deleted.")
    return Path(folder)


def local_path(name):
    path = PureWindowsPath(name)
    return local_folder(str(path.parent)) / path.name if path.drive else local_folder(str(Path(name).parent)) / Path(name).name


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
    """What assetcraft left in ComfyUI: its jobs, the records of its files by path, and how many files are others'."""
    jobs = {job for job, entry in json.loads(call("/history")).items() if str(entry["prompt"][3].get("client_id", "")).startswith(JOB)}
    ours, others = {}, set()
    for kind, mine in (("input", lambda r: SENT.fullmatch(r["name"])),
                       ("output", lambda r: r.get("loader_path", "").startswith("assetcraft/")),
                       ("temp", lambda r: r.get("job_id") in jobs)):
        for record in comfy_records(kind):
            path = (record.get("metadata") or {}).get("file_path")
            if path and mine(record):
                ours.setdefault(path, []).append(record)
            else:
                others.add(path or record["id"])
    return jobs, ours, len(others)


def comfy_summary(jobs, ours, others):
    total = sum(records[0].get("size") or 0 for records in ours.values())
    return (f"ComfyUI: {len(ours)} copies of assetcraft's files, {total / 1e6:.1f} MB, and {len(jobs)} of its jobs in the history"
            + (f". {others} other files stay" if others else ""))


def clean_comfyui(yes):
    if yes:
        queue = json.loads(call("/queue"))
        if queue.get("queue_running") or queue.get("queue_pending"):
            sys.exit("ComfyUI is still making something, which may need these files. Run this again when it's done.")
    jobs, ours, others = comfy_leftovers()
    print(comfy_summary(jobs, ours, others))
    folders = {}
    for path in ours:
        folder = str(PureWindowsPath(path).parent if PureWindowsPath(path).drive else Path(path).parent)
        folders[folder] = folders.get(folder, 0) + 1
    for folder, count in folders.items():
        print(f"  {count} in {folder}")
    if others:
        print("  Restarting ComfyUI empties its temp folder and its history, whoever made what's in them.")
    if not yes:
        return
    paths = {path: local_path(path) for path in ours}  # all of them first, so that a folder out of reach stops it before anything goes
    for path, records in ours.items():
        paths[path].unlink(missing_ok=True)
        for record in records:
            call(f"/api/assets/{record['id']}", method="DELETE")
    if jobs:
        call("/history", {"delete": sorted(jobs)})
    print("deleted them from ComfyUI")


# ---------------------------------------------------------------- the command

def show_all(root):
    game = game_files(root)
    for thing in things(root):
        files = files_in(root / ".assets" / thing)
        kept = [f for d in kept_for(root, thing) for f in files_in(d)]
        line = f"{thing}: {len(files)} files, {size(files)}"
        if files:
            last = datetime.date.fromtimestamp(max(f.stat().st_mtime for f in files))
            line += f", last changed {last}, {sum(in_game(f, game) is not None for f in files)} of them also in the game"
        print(line + (f". Clips and overlays, {size(kept)}" if kept else ""))
    if not things(root):
        print(f"Nothing made for {root.name} is left.")
    try:
        print(comfy_summary(*comfy_leftovers()))
    except SystemExit as e:  # the rest can be cleaned without it
        print(e)
    print("\nTo see what would go: assetcraft clean <thing>, or assetcraft clean --comfyui. With --yes, it goes.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("thing", nargs="*", help="a folder in .assets/, such as robot")
    p.add_argument("--takes", action="store_true", help="also delete its clips and overlays, for when its animations are final")
    p.add_argument("--comfyui", action="store_true", help="the copies in ComfyUI, for every repository")
    p.add_argument("--yes", action="store_true", help="delete it. There's no way back, since git has none of it")
    a = p.parse_args()
    if a.takes and not a.thing:
        p.error("--takes goes with a <thing>.")
    if not a.thing and not a.comfyui:
        if a.yes:
            p.error("--yes goes with a <thing> or --comfyui.")
        return show_all(repo())
    if a.thing:
        root = repo()
        have = things(root)
        if unknown := [t for t in a.thing if t not in have]:
            sys.exit(f"There's no {', '.join(unknown)} here. There is: {', '.join(have) or 'nothing'}.")
        game = game_files(root)
        for thing in dict.fromkeys(a.thing):
            clean_thing(root, thing, game, a.takes, a.yes)
    if a.comfyui:
        clean_comfyui(a.yes)
    if not a.yes:
        print("\nNothing was deleted. Copy what you want to keep into the game, then run it again with --yes.")
