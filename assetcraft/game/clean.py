"""Deletes drafts, once another version is accepted or when they're not wanted, and what ComfyUI keeps. Only what assetcraft made."""
import json
import re
import shutil
import sys
import urllib.parse
from pathlib import Path

import yaml

from ..animation import overlay
from ..animation.takes import WORK
from ..shared.comfyui import JOB, call
from ..shared.docs import thrown_away
from ..shared.files import HOME, KINDS, NAME, WAS_SEQUENCE, assets, digest, repo, size
from .made import LOG, drop_codes, items, logged, overlays_of, stays_for_others
from .sources import drafts_of, is_accepted

MADE_FROM = ("from", "refs", "keep_mask", "palette", "on")  # what names files in prompts.jsonl
# The names `upload_hashed` gives. `encode` is from an older assetcraft.
SENT = re.compile(r"(ref|cut|motion|voice|encode)-[0-9a-f]{12}\.\w+")


def files_in(paths):
    return [p for path in paths for p in (sorted(path.rglob("*")) if path.is_dir() else [path]) if p.is_file()]


def place(path):
    """Its whole path, but for a link itself: one that the user put among the drafts goes, and never what it's to."""
    return path.parent.resolve() / path.name


# ---------------------------------------------------------------- the drafts

def files_of(root, object, kind, what):
    """Everything that's there of one asset's drafts: its versions, its clips, and the pages made to look at."""
    folder = assets(root) / object
    found = [i.path for i in items(root, object) if (i.kind, i.what) == (kind, what) and i.path]
    if kind == "animation":
        found.append(WORK / root.name / object / what)
    elif kind == "overlay":
        found += overlay.files_of(object, what)
    elif kind == "sequence":
        file = Path(logged(folder).get(f"{what}.webp", {}).get("sequence", folder / f"{what}.yaml"))
        if file.parent == folder:
            found += [file, folder / what, *cut_for(folder, file)]
    found += [HOME / "previews" / f"{object}-{p.stem}-frames.png" for p in found if p.suffix == ".webp"]
    return [p for p in dict.fromkeys(found) if p.exists()]


def cut_for(folder, file):
    """The pieces that `assetcraft parts cut` made for a sequence."""
    log_of = logged(folder)
    return [p for p in in_yaml(file) if p.parent == folder and log_of.get(p.name, {}).get("kind") == "cut"]


def in_yaml(file):
    """The files that a sequence or a rig names, from its own folder."""
    try:
        todo = [yaml.safe_load(file.read_text())]
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return []
    found = []
    while todo:
        value = todo.pop()
        if isinstance(value, (dict, list)):
            todo += value.values() if isinstance(value, dict) else value
        elif isinstance(value, str) and len(value) < 300 and (path := file.parent / value).is_file():
            found.append(place(path))
    return found


def used_in(root, folder, going):
    """The files that an object's drafts are made from, but for the drafts that are going."""
    used, log_of = set(), logged(folder)
    for path in folder.iterdir():
        if not path.is_file() or place(path) in going:
            continue
        if path.suffix in (".yaml", ".yml"):
            used.update(in_yaml(path))
        entry = log_of.get(path.name, {})
        for key in MADE_FROM:
            value = entry.get(key) or []
            for text in value if isinstance(value, list) else [value]:
                used.update(place(p) for p in (root / text, folder / text, folder / Path(text).name) if p.is_file())
    return used


def remove(root, going):
    """Delete these drafts. One that another draft is made from stays until that one is done, without being a draft itself."""
    folders = [d for d in assets(root).glob("*") if d.is_dir()]
    named = {place(i.path): i for d in folders for i in items(root, d.name) if i.path}
    going = {place(p) for p in going if p.exists()}
    asked = set(going)
    for d in folders:
        log_of = logged(d)
        going |= {place(p) for p in d.iterdir() if p.is_file() and stays_for_others(d, p, log_of)}
    used = set().union(*(used_in(root, d, going) for d in folders))
    gone, stay = sorted(going - used), sorted(going & used & asked)
    gone = [p for p in gone if not any(p != q and p.is_relative_to(q) for q in gone)]  # what's in a folder goes with it
    room = size(files_in(gone))
    for path in gone:
        shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
    for path in stay:
        entry = logged(path.parent).get(path.name) or {"kind": named[path].kind, "what": named[path].what, "file": path.name} if path in named else None
        if entry:
            with (path.parent / LOG).open("a") as f:
                f.write(json.dumps({**entry, "stays": digest(path)}) + "\n")
    for d in folders:
        tidy(root, d)
    return [p for p in gone if p in asked], stay, room


def tidy(root, folder):
    """Take away what's of no use when the drafts it was for are gone."""
    drop_codes(folder)
    for d in folder.iterdir():
        if d.is_dir() and d.name not in KINDS and not any(d.iterdir()):
            d.rmdir()
    if not any(p.is_file() and p.name != LOG for p in folder.iterdir()) and not any(p.is_dir() and p.name not in KINDS for p in folder.iterdir()):
        (folder / LOG).unlink(missing_ok=True)
    if not any(folder.iterdir()):
        folder.rmdir()
    for work in (WORK / root.name / folder.name, overlay.WORK / root.name / folder.name):
        if work.is_dir() and not any(d.is_dir() for d in work.iterdir()):
            shutil.rmtree(work)


def show(root, paths):
    """Their names, for a line of a few of them."""
    names = [str(p.relative_to(assets(root))) if p.is_relative_to(assets(root)) else f"{p.name}/" if p.is_dir() else p.name for p in paths]
    return ", ".join(names[:8]) + (f" and {len(names) - 8} more" if len(names) > 8 else "")


def objects(root):
    places = [assets(root), WORK / root.name, overlay.WORK / root.name]
    return sorted({d.name for place in places if place.is_dir() for d in place.iterdir() if d.is_dir() and not d.is_symlink()})


def clean(root, object, wanted, yes):
    """Throw drafts away: one asset's, or all of an object's. What's accepted stays, and is what there is again."""
    drafts = drafts_of(root, object)
    drafts |= {("overlay", what): [] for what in overlays_of(object) if ("overlay", what) not in drafts}
    if wanted:
        what, kind = wanted
        drafts = {k: v for k, v in drafts.items() if k[1] == what and kind in (None, k[0])}
        if not drafts:
            sys.exit(f"{object}/{what} has no drafts. `assetcraft list` has what there is.")
        if len(drafts) > 1:
            sys.exit(f"{object}/{what} is {' and '.join(k for k, _ in sorted(drafts))}. Say which with --kind.")
    going = [p for kind, what in drafts for p in files_of(root, object, kind, what)]
    folder = assets(root) / object
    if not wanted:  # and whatever else is beside them, such as a rig
        others = [p for p in folder.iterdir() if p.name != LOG and not (p.is_dir() and p.name in (*KINDS, WAS_SEQUENCE))] if folder.is_dir() else []
        going += [d / object for d in (WORK / root.name, overlay.WORK / root.name) if (d / object).is_dir()] + others
    going = list(dict.fromkeys(going))
    if not going:
        return print(f"{object} has no drafts")
    back = [f"{kind} {what}" for kind, what in drafts if is_accepted(root, object, kind, what)]
    lost = [f"{kind} {what}" for kind, what in drafts if f"{kind} {what}" not in back]
    print(f"{object}: {show(root, going)}, {size(files_in(going))}")
    if back:
        print("  back to the accepted one:", ", ".join(back))
    if lost:
        print("  never accepted, so gone for good:", ", ".join(lost))
    if not yes:
        return
    _, stay, _ = remove(root, going)
    for kind, what in drafts:
        thrown_away(root, object, what, kind, f"{kind} {what}" in back)
    print("deleted them" + (f", but for {show(root, stay)}, which another draft is made from" if stay else ""))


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
    found = {object: drafts for object in objects(root) if (drafts := drafts_of(root, object))}
    for object, drafts in found.items():
        paths = [p for kind, what in drafts for p in files_of(root, object, kind, what)]
        print(f"{object}: {', '.join(f'{kind} {what}' for kind, what in drafts)}, {size(files_in(paths))}")
    if not found:
        print(f"{root.name} has no drafts.")
    try:
        print(comfy_summary(*comfy_leftovers()))
    except SystemExit as e:  # the rest can be cleaned without it
        print(e)
    print("\nTo see what would go: assetcraft clean <object>, <object>/<asset>, or --comfyui. With --yes, it goes.")


def clean_all(a):
    if not a.object and not a.comfyui:
        return show_all(repo())
    if a.object:
        root, have = repo(), objects(repo())
        for name in dict.fromkeys(a.object):
            object, _, what = name.partition("/")
            if what and not NAME.fullmatch(name) or object not in have:
                sys.exit(f"There's no {name} here. There is: {', '.join(have) or 'nothing'}.")
            clean(root, object, (what, a.kind) if what else None, a.yes)
    if a.comfyui:
        clean_comfyui(a.yes)
    if not a.yes:
        print("\nNothing was deleted. With --yes, it goes.")
