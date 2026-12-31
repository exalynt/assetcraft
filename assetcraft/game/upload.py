"""Sends what's published to a bucket, for `publish` and `export`.

A file's name in a bucket has its sha1 in it, so a version that's published later is another file, and nothing there is ever written over or deleted:
a game that's out already goes on loading what it was built with. What went where is in each asset's record, for git, so nothing has to ask the
bucket what's in it.

With `packs`, the small sounds are in packs too: files of up to LIMIT with the sounds of one object one after another, unchanged, so that a game
loads a few files and not hundreds. Which ones go together, and which in none, its doc can say, as shared/packs.py reads it. Each sound is still
there by itself, which is what the manifest says until `export` has put it in a pack.
"""
import hashlib
from concurrent.futures import ThreadPoolExecutor

from ..shared.bucket import Bucket, Failed, usable
from ..shared.files import files_told
from ..shared.kept import copies, key_of, packed_in, records, went
from ..shared.keys import missing
from ..shared.packs import group_for

AT_ONCE = 8
SMALL = 200_000  # bytes. A larger sound is only by itself
LIMIT = 1_000_000  # bytes in one pack
SOUNDS = ("sfx", "voice", "sound")  # the kinds that can be


def bucket_of(dest):
    keys = usable(dest)
    if not keys:
        raise Failed(missing(dest))
    return Bucket(dest, keys)


def each(those, do):
    """Do it for all of them, a few at a time. What's wrong with one is mostly wrong with all, so the first that fails is the last that's begun.
    Returns what each gave, for those that were done, and what was wrong."""
    done, wrong = {}, []

    def one(this):
        if not wrong:
            try:
                done[this] = do(this)
            except Failed as e:
                wrong.append(str(e))
    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(one, those))
    return done, wrong[0] if wrong else None


# docqet:implements capability:host-published-assets
def send(root, dest, those, sure=False):
    """Put the files of these assets there: each its record, and the finished file of each key. With `sure`, also ask for those that were put there
    before, and read them. Returns how many are new there, and what's wrong, or None."""
    files = {}
    for record, to in those:
        had = copies(record, dest.id)
        files |= {key: root / finished for key, finished in to.items() if sure or had.get(key) != record["finished"][finished]}
    if not files:
        return 0, None
    if gone := [p.relative_to(root).as_posix() for p in files.values() if not p.is_file()]:
        return 0, f"{files_told(gone)} isn't on this computer. Run: assetcraft pull"
    try:
        bucket = bucket_of(dest)
    except Failed as e:
        return 0, str(e)
    done, wrong = each(files, lambda key: bucket.put(key, files[key].read_bytes(), sure))
    there = [(record, {"exported": {key: record["finished"][finished] for key, finished in to.items()}})
             for record, to in those if all(key in done or key not in files for key in to)]
    went(root, dest.id, [(r, new) for r, new in there if copies(r, dest.id) != new["exported"]])
    return sum(done.values()), wrong


# ---------------------------------------------------------------- packs

# docqet:gap gap:lost-pack-goes-unnoticed
def to_pack(root, dest, doc, object):
    """The sounds of an object to put in new packs, by the group that its doc has them in: those that are in none as they are now, and with them those
    of packs that are half empty, or that a sound has left for another group. And the records of those that are in no pack anymore."""
    loose, packs, left, out = {}, {}, set(), []
    for record in records(root, object):
        if record["kind"] not in SOUNDS or len(record["finished"]) != 1:
            continue
        (finished, sha1), = record["finished"].items()
        path, group = root / finished, group_for(doc, record)
        pack, was = packed_in(record, dest.id, group), record.get("packed", {}).get(dest.id)
        if was and not pack and was["sha1"] == sha1:
            left.add(was["pack"])
        if group is False:
            out += [record] if was else []
        elif not path.is_file() or path.stat().st_size > SMALL or sha1 not in copies(record, dest.id).values():
            continue
        elif pack:
            packs.setdefault((group, pack["pack"]), []).append((record, path))
        else:
            loose.setdefault(group, []).append((record, path))
    fresh = {*loose, *(group for group, name in packs if name in left)}
    for (group, name), those in packs.items():
        if name in left or group in fresh and sum(p.stat().st_size for _, p in those) < LIMIT / 2:
            loose.setdefault(group, []).extend(those)
    return {group: sorted(those, key=lambda one: key_of(one[0])) for group, those in loose.items()}, out


# docqet:implements capability:pack-small-sounds
def pack(root, dest, docs, objects):
    """Put the small sounds of these objects in packs there. Returns how many packs are new, and what's wrong, or None."""
    packs, gone, start = {}, [], dest.path.partition("{")[0].rpartition("/")[0]
    for object in objects:
        loose, out = to_pack(root, dest, docs.object(object), object)
        gone += [(record, {"packed": None}) for record in out]
        for group, those in loose.items():
            called, said = (f"{object}.{group}", {"group": group}) if group else (object, {})  # an ID has no dot, so no two have one name
            data, inside = b"", []
            for record, path in [*those, (None, None)]:
                sound = path.read_bytes() if path else b""
                if inside and (not path or len(data) + len(sound) > LIMIT):
                    name = f"{f'{start}/' if start else ''}packs/{called}-{hashlib.sha1(data).hexdigest()[:10]}.bin"
                    packs[name] = data, [(r, {"packed": {"pack": name, **at}}) for r, at in inside]
                    data, inside = b"", []
                if path:
                    inside.append((record, {"at": len(data), "bytes": len(sound), "sha1": hashlib.sha1(sound).hexdigest(), **said}))
                    data += sound
    done, wrong = {}, None
    if packs:
        try:
            bucket = bucket_of(dest)
        except Failed as e:
            return 0, str(e)
        done, wrong = each(packs, lambda name: bucket.put(name, packs[name][0]))
    # Those that are out are only forgotten once the packs they were in are made again without them, or the next try wouldn't know of it.
    went(root, dest.id, [one for name in done for one in packs[name][1]] + ([] if wrong else gone))
    return sum(done.values()), wrong
