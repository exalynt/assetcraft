"""How the project's .assetcraft/sources/ is laid out: the record of each published asset, and the files it's made from.

Nothing else knows, so whatever reads or writes one goes through here. An object has a folder there, with:

- `sources.jsonl`: a line for each asset, its record, in order of its kind and its name, so that git shows which ones changed. One that gets larger
  than LIMIT is split in half, in `sources-2.jsonl` and so on, which are read as one.
- `files/<sha1>.<ending>`: each different file that its pictures and sounds are made from, once. The records have their names.
- `<kind>/<asset>/`: what an animation, an overlay, a sequence or an effect is made from, which are read as whole folders.

Only Python's standard library, as in files.py.
"""
import contextlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

from .files import HOME, digest, name_here, sources_in

RECORDS, FILES = "sources.jsonl", "files"
FOLDERS = ("animation", "overlay", "sequence", "effect")  # the kinds with a folder of their own
LIMIT = 5_000_000  # bytes of one file of records
LOCAL = "local"  # what a record calls the project's own copies, among the places it has been put
PART, HASHED = re.compile(r"sources(?:-(\d+))?\.jsonl"), re.compile(r"[0-9a-f]{40}(\.[^.]+)?")
READ = {}  # the lines of each file of records, for as long as it's the same


# ---------------------------------------------------------------- where things are

def home_of(root, object, kind, what):
    """The folder with what an animation, an overlay, a sequence or an effect is made from."""
    return sources_in(root) / object / kind / what


def homes(root, object, kind, having):
    """The folder of each asset of one of those kinds that has this file in it, of one object or of all."""
    return [p.parent for p in sorted(sources_in(root).glob(f"{object or '*'}/{kind}/*/{having}"))]


def sources_of(root, record):
    """Where what it's made from is, to say: its own folder, or its object's."""
    object, what = record["name"].split("/")
    return home_of(root, object, record["kind"], what) if record["kind"] in FOLDERS else sources_in(root) / object


def file_in(place, record, name):
    if record["kind"] in FOLDERS:
        return place / record["kind"] / record["name"].split("/")[1] / name
    return place / FILES / hashed(name, record.get("files", {}).get(name, {}).get("sha1"))


def hashed(name, sha1):
    return f"{sha1}{Path(name).suffix}" if sha1 else name  # which isn't there


def source_file(root, record, name):
    """Where a file that it's made from is, by its name in the record. One that only the computer it was made on has isn't there."""
    return file_in(sources_in(root) / record["name"].split("/")[0], record, name)


def name_of(root, path):
    """What a file is called in the records, for one of `files/`, or else what it's called itself."""
    place = path.parent.parent
    if path.parent.name != FILES or place.parent != sources_in(root).resolve():
        return path.name
    return next((name for r in records(root, place.name) if r["kind"] not in FOLDERS for name, f in r.get("files", {}).items()
                 if hashed(name, f.get("sha1")) == path.name), path.name)


def codes_in(root):
    """Every effect's code that's kept with something."""
    return sources_in(root).glob("*/*/*/**/*.js")


# ---------------------------------------------------------------- reading the records

def key_of(record):
    return record["kind"], record["name"].split("/")[1]


def parts(place):
    """An object's files of records, the first one first."""
    found = [(int(m[1] or 1), p) for p in place.glob("sources*.jsonl") if (m := PART.fullmatch(p.name))]
    return [p for _, p in sorted(found)]


def lines_in(text, path):
    """The line of each asset, by its kind and its name."""
    found = {}
    for n, line in enumerate(text.split("\n"), 1):  # and not by splitlines, which also splits at what can be in a record
        if not (line := line.strip()):
            continue
        try:
            key = key_of(json.loads(line))
        except (ValueError, KeyError, TypeError, IndexError):
            sys.exit(f"Line {n} of {path} isn't an asset's record. If that's a conflict of git's, keep the lines of both sides, take out the lines "
                     "with <<<<<<<, ======= and >>>>>>>, and of an asset that's in it twice, keep the one that goes with its published file.")
        if found.setdefault(key, line) != line:
            twice(key, path)
    return found


def twice(key, path):
    sys.exit(f"{key[0]} {path.parent.name}/{key[1]} is in the records twice, and not the same, in {path}. "
             "Keep the line whose `finished` goes with its published file, and take the other out.")


def read_part(path):
    at = path.stat()
    stamp = at.st_mtime_ns, at.st_size, at.st_ino
    if READ.get(path, (None,))[0] != stamp:
        READ[path] = stamp, lines_in(path.read_text(encoding="utf-8"), path)
    return READ[path][1]


def lines_of(place):
    """Each asset's line, with the file it's in. One can be the same in two of them, when splitting one was stopped halfway."""
    found = {}
    for path in parts(place):
        for key, line in read_part(path).items():
            if found.setdefault(key, (path, line))[1] != line:
                twice(key, path)
    return found


def record_at(root, object, kind, what):
    """What's written down of one asset, or None when nothing is kept of it."""
    _, line = lines_of(sources_in(root) / object).get((kind, what), (None, None))
    return line and json.loads(line)


def records(root, object=None, kind=None):
    """What's written down of each asset, of one object or of all, and of one kind or of all."""
    places = [sources_in(root) / object] if object else sorted({p.parent for p in sources_in(root).glob("*/sources*.jsonl")})
    return [json.loads(line) for place in places for key, (_, line) in sorted(lines_of(place).items()) if kind in (None, key[0])]


def record_file(root, object, kind, what):
    """The file that its record is in, or would be."""
    place = sources_in(root) / object
    found = lines_of(place)
    return found[kind, what][0] if (kind, what) in found else place / RECORDS


def copies(record, where=LOCAL):
    """What went where in one destination, by its path or its key there, and the sha1 of what was put there."""
    return record.get("exported", {}).get(where, {})


def with_copies(record, those, where=LOCAL):
    """Write that down in the record, beside whatever is known of other places."""
    record["exported"] = {**record.get("exported", {}), where: those}


def packed_in(record, where, group=None):
    """The pack that a sound is in at a destination, with where in it, or None when it isn't in one as it is now, or was put there with another
    `group` than its doc has it in now, as packs.py says it."""
    said = record.get("packed", {}).get(where)
    return said if said and said["sha1"] in record["finished"].values() and said.get("group") == group else None


# ---------------------------------------------------------------- writing them

@contextlib.contextmanager
def locked(root):
    """While this is open, no other command changes what's kept of this project."""
    path = HOME / "locks" / name_here(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as f:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            while True:
                with contextlib.suppress(OSError):  # it gives up after ten seconds
                    msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
                    break
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def line_for(record):
    return json.dumps(record, ensure_ascii=False)


def save(place, changes):
    """Change these assets' lines, by their kind and name, or take out those that are None. Each stays in the file it's in."""
    found, held = lines_of(place), {p: {} for p in parts(place)}
    for key, (path, line) in found.items():
        held[path][key] = line
    starts = sorted((min(each), path) for path, each in held.items() if each)
    for key, line in changes.items():
        path = found[key][0] if key in found else next((p for first, p in reversed(starts) if first <= key), starts[0][1] if starts else place / RECORDS)
        if line is None:
            held.get(path, {}).pop(key, None)
        else:
            held.setdefault(path, {})[key] = line
    for path, each in held.items():
        write_part(path, each)


def write_part(path, each):
    if not each:
        return path.unlink(missing_ok=True)
    keys, data = sorted(each), "".join(f"{each[key]}\n" for key in sorted(each)).encode()
    if len(data) > LIMIT and len(keys) > 1:
        half, n = 0, 0
        while n < len(keys) - 1 and (not n or half < len(data) / 2):
            half, n = half + len(each[keys[n]].encode()) + 1, n + 1
        path.parent.mkdir(parents=True, exist_ok=True)
        other = path.with_name(f"sources-{max([1, *(int(PART.fullmatch(p.name)[1] or 1) for p in parts(path.parent))]) + 1}.jsonl")
        write_part(other, {key: each[key] for key in keys[n:]})  # first, so that nothing is ever in neither
        return write_part(path, {key: each[key] for key in keys[:n]})
    if path.is_file() and path.read_bytes() == data:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_suffix(".new")
    new.write_bytes(data)
    os.replace(new, path)  # whole, or not at all


def put_files(place, record, new):
    """Put the files in `new` that an asset is made from in its object's folder. Its record is told what each one is, and isn't written yet."""
    if record["kind"] in FOLDERS:
        home = file_in(place, record, "")
        home.parent.mkdir(parents=True, exist_ok=True)
        if home.exists():
            shutil.rmtree(home)
        shutil.copytree(new, home)
    else:
        for path in sorted(p for p in new.iterdir() if p.is_file()):
            record.setdefault("files", {}).setdefault(path.name, {})["sha1"] = digest(path)
            to = file_in(place, record, path.name)
            if not to.is_file():
                to.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, to.with_suffix(".new"))
                os.replace(to.with_suffix(".new"), to)


def put(root, *those):
    """Keep these assets: each its record, and a folder with the files it's made from, in the place of what was kept of it before."""
    with locked(root):
        for record, new in those:
            place = sources_in(root) / record["name"].split("/")[0]
            put_files(place, record, new)
            save(place, {key_of(record): line_for(record)})
            tidy(place)


def write_record(root, record):
    """Change what's written down of an asset that's kept already."""
    with locked(root):
        save(sources_in(root) / record["name"].split("/")[0], {key_of(record): line_for(record)})


def went(root, where, those):
    """Write down what of these assets went to a destination: each its record, with its new `exported` or `packed` there, or None for one that's in no pack
    anymore. Sending takes a while, so one that was published again meanwhile, or is gone, is left as it is."""
    by_place = {}
    for record, new in those:
        by_place.setdefault(sources_in(root) / record["name"].split("/")[0], []).append((record, new))
    with locked(root):
        for place, some in by_place.items():
            found, changes = lines_of(place), {}
            for record, new in some:
                now = json.loads(found.get(key_of(record), (None, "null"))[1])
                if not now or now["finished"] != record["finished"]:
                    continue
                for key, said in new.items():
                    for one in (now, record):  # and the one given, for whoever goes on with it
                        one[key] = {k: v for k, v in {**one.get(key, {}), where: said}.items() if v is not None}
                changes[key_of(record)] = line_for(now)
            save(place, changes)


def remove(root, record):
    """Take out all that's kept of an asset."""
    place = sources_in(root) / record["name"].split("/")[0]
    with locked(root):
        save(place, {key_of(record): None})
        if record["kind"] in FOLDERS:
            shutil.rmtree(file_in(place, record, ""), ignore_errors=True)
        tidy(place)


def used_in(place):
    """How many assets of an object each file in `files/` is for."""
    used = {}
    for _, line in lines_of(place).values():
        if (record := json.loads(line))["kind"] not in FOLDERS:
            for name in {hashed(name, f.get("sha1")) for name, f in record.get("files", {}).items()}:
                used[name] = used.get(name, 0) + 1
    return used


def tidy(place):
    """Delete the files that no asset is made from anymore, and the folders that are empty."""
    used = used_in(place)
    for path in (place / FILES).glob("*"):
        if HASHED.fullmatch(path.name) and path.name not in used:
            path.unlink()
    for folder in (place / FILES, *(place / kind for kind in FOLDERS), place):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()


def own_files(root, record):
    """The files that only this asset is made from, so that go with it."""
    place = sources_in(root) / record["name"].split("/")[0]
    if record["kind"] in FOLDERS:
        return sorted(p for p in file_in(place, record, "").rglob("*") if p.is_file())
    used = used_in(place)
    those = {file_in(place, record, name) for name in record.get("files", {})}
    return sorted(p for p in those if used.get(p.name, 0) < 2 and p.is_file())


def added(root, record, new):
    """How many bytes keeping it adds to the project, but for the files that are there already."""
    place = sources_in(root) / record["name"].split("/")[0]
    files = [p for p in new.rglob("*") if p.is_file()]
    there = {p.name for p in (place / FILES).glob("*")} if record["kind"] not in FOLDERS else ()
    fresh = {digest(p): p for p in files if hashed(p.name, digest(p)) not in there}
    return len(line_for(record).encode()) + 1 + sum(p.stat().st_size for p in fresh.values())


# ---------------------------------------------------------------- renaming

def naming(root):
    """The files that can name other assets."""
    return [p for name in ("settings.json", "sources*.jsonl", "*.yaml", "*.yml", "*.py") for p in sources_in(root).rglob(name)]


def named_again(root, changed):
    """After those were changed: a file in `files/` is called by what's in it, so give it its new name, and the records too."""
    with locked(root):
        for path in [p for p in changed if p.parent.name == FILES]:
            sha1, place, changes = digest(path), path.parent.parent, {}
            for key, (_, line) in lines_of(place).items():
                record = json.loads(line)
                if those := [f for name, f in record.get("files", {}).items() if hashed(name, f.get("sha1")) == path.name and key[0] not in FOLDERS]:
                    for f in those:
                        f["sha1"] = sha1
                    changes[key] = line_for(record)
            path.replace(path.with_stem(sha1))
            save(place, changes)


# ---------------------------------------------------------------- how it was laid out before 0.4.0

def old_records(root):
    """When each asset had a folder of its own, with its record in source.json."""
    return sources_in(root).glob("*/*/*/source.json")


def refuse_old(root):
    if next(old_records(root), None):
        sys.exit("What this project's assets are made from is kept as an older assetcraft did it. To see what changing that does: assetcraft convert\n"
                 "Everybody who works on the project needs this assetcraft from then on.")
