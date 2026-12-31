"""Sends what's published to a bucket, for `publish` and `export`.

A file's name in a bucket has its sha1 in it, so a version that's published later is another file, and nothing there is ever written over or deleted:
a game that's out already goes on loading what it was built with. What went where is in each asset's record, for git, so nothing has to ask the
bucket what's in it.

With `packs`, the small sounds are in packs too: files of up to LIMIT with the sounds of one object one after another, unchanged, so that a game
loads a few files and not hundreds. Each sound is still there by itself, which is what the manifest says until `export` has put it in a pack.
"""
import hashlib
from concurrent.futures import ThreadPoolExecutor

from ..shared.bucket import Bucket, Failed, usable
from ..shared.files import files_told
from ..shared.kept import copies, key_of, packed_in, records, went
from ..shared.keys import missing

AT_ONCE = 8
SMALL = 200_000  # bytes. A larger sound is only by itself
LIMIT = 1_000_000  # bytes in one pack
SOUNDS = ("sfx", "voice", "sound")  # music is played while it loads, so it's never in a pack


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
def to_pack(root, dest, object):
    """The sounds of an object to put in new packs: those that are in none as they are now, and with them those of packs that are half empty."""
    loose, packs = [], {}
    for record in records(root, object):
        if record["kind"] not in SOUNDS or len(record["finished"]) != 1:
            continue
        (finished, sha1), = record["finished"].items()
        path = root / finished
        if not path.is_file() or path.stat().st_size > SMALL or sha1 not in copies(record, dest.id).values():
            continue
        if pack := packed_in(record, dest.id):
            packs.setdefault(pack["pack"], []).append((record, path))
        else:
            loose.append((record, path))
    if loose:
        loose += [one for those in packs.values() if sum(p.stat().st_size for _, p in those) < LIMIT / 2 for one in those]
    return sorted(loose, key=lambda one: key_of(one[0]))


# docqet:implements capability:pack-small-sounds
def pack(root, dest, objects):
    """Put the small sounds of these objects in packs there. Returns how many packs are new, and what's wrong, or None."""
    packs, start = {}, dest.path.partition("{")[0].rpartition("/")[0]
    for object in objects:
        data, inside = b"", []
        for record, path in [*to_pack(root, dest, object), (None, None)]:
            sound = path.read_bytes() if path else b""
            if inside and (not path or len(data) + len(sound) > LIMIT):
                name = f"{f'{start}/' if start else ''}packs/{object}-{hashlib.sha1(data).hexdigest()[:10]}.bin"
                packs[name] = data, [(r, {"packed": {"pack": name, **at}}) for r, at in inside]
                data, inside = b"", []
            if path:
                inside.append((record, {"at": len(data), "bytes": len(sound), "sha1": hashlib.sha1(sound).hexdigest()}))
                data += sound
    if not packs:
        return 0, None
    try:
        bucket = bucket_of(dest)
    except Failed as e:
        return 0, str(e)
    done, wrong = each(packs, lambda name: bucket.put(name, packs[name][0]))
    went(root, dest.id, [one for name in done for one in packs[name][1]])
    return sum(done.values()), wrong
