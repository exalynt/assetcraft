"""Gets published files back from where they went, for a project whose git leaves them out, and says whether they could be."""
import hashlib
import os
import sys

from ..shared.bucket import Failed, getter
from ..shared.destinations import destinations
from ..shared.docs import read
from ..shared.files import digest, files_told, published_in, repo
from ..shared.kept import LOCAL, copies
from .export import wanted
from .upload import each


def right(data, sha1):
    return data is not None and hashlib.sha1(data).hexdigest() == sha1


def how(data, sha1):
    return "missing" if data is None else "same" if right(data, sha1) else "changed"


# docqet:implements capability:restore-published-files rule:restored-files-are-the-published-ones
def pull(a):
    """Get the published files that aren't on this computer from wherever they went. With `check`, only see that every one can be had."""
    root = repo()
    docs, home = read(root), published_in(root).resolve()
    want = {f: (sha1, r) for r in wanted(root, docs, a.what, None) for f, sha1 in r["finished"].items() if a.check or not (root / f).exists()}
    if odd := next((f for f in want if not (root / f).resolve().is_relative_to(home)), None):
        sys.exit(f"{odd} isn't in .assetcraft/published/, so its record isn't right. Nothing was written.")
    if not want:
        return print("Every published file is here already." if wanted(root, docs, a.what, None) else "Nothing is published yet.")
    buckets = [d for d in destinations(docs) if d.bucket]
    if a.check:
        return check(want, buckets)
    got, wrongs = {}, []

    def keep(finished, data):
        path = root / finished
        path.parent.mkdir(parents=True, exist_ok=True)
        new = path.with_name(path.name + ".new")
        new.write_bytes(data)
        os.replace(new, path)  # whole, or not at all

    for finished, (sha1, record) in want.items():  # the project may have a copy
        there = [root / name for name, its in copies(record).items() if its == sha1]
        if path := next((p for p in there if p.is_file() and digest(p) == sha1), None):
            keep(finished, path.read_bytes())
            got[finished] = LOCAL
    for dest in buckets:
        keys = {f: key for f, (sha1, r) in want.items() if f not in got for key, its in copies(r, dest.id).items() if its == sha1}
        if not keys:
            continue
        try:
            get = getter(dest)
        except Failed as e:
            wrongs.append(f"{dest.id}: {e}")
            continue

        def one(finished, get=get, keys=keys):
            data = get(keys[finished])
            if same := right(data, want[finished][0]):
                keep(finished, data)
            return same
        done, wrong = each(keys, one)
        got |= {f: dest.id for f, same in done.items() if same}
        wrongs += [f"{dest.id}: {wrong}"] if wrong else []
        if odd := [f for f, same in done.items() if not same]:
            wrongs.append(f"{dest.id}: {files_told(odd)} isn't there anymore, or isn't the same")
    for where in dict.fromkeys(got.values()):
        n = sum(w == where for w in got.values())
        print(f"{n} {'file' if n == 1 else 'files'} from {'the project' if where == LOCAL else where}, each the same as what was published")
    if got:
        print("To put the project's own copies back too: assetcraft export")
    if left := [f for f in want if f not in got]:
        sys.exit("\n".join([*wrongs, f"Still not here: {files_told(left)}. If git has it, take it from there, or publish it again."]))


# docqet:implements capability:restore-published-files
def check(want, buckets):
    """Whether each bucket has every published file, by getting them all. It writes nothing."""
    if not buckets:
        sys.exit("There's no bucket in `destinations`, in .assetcraft/project.md.")
    bad = []
    for dest in buckets:
        keys = {f: key for f, (sha1, r) in want.items() for key, its in copies(r, dest.id).items() if its == sha1}
        try:
            get = getter(dest)
            done, wrong = each(keys, lambda f, get=get, keys=keys: how(get(keys[f]), want[f][0]))
        except Failed as e:
            done, wrong = {}, str(e)
        print(f"{dest.id}: {sum(is_ == 'same' for is_ in done.values())} of {len(want)} published files are there, and the same")
        if wrong:
            bad.append(f"{dest.id}: {wrong}")
            continue
        if odd := [keys[f] for f in want if done.get(f) == "changed"]:
            bad.append(f"in {dest.id}, but not the same: {files_told(odd)}. Nothing there is written over, so delete it there, and then run: "
                       "assetcraft export --again")
        if lost := [f for f in want if done.get(f, "missing") == "missing"]:
            bad.append(f"not in {dest.id}: {files_told(lost)}. To put it there: assetcraft export --again")
    if bad:
        sys.exit("\n".join(bad))
