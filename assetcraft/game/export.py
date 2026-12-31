"""Copies what's published to where the project loads it.

Where that is, an asset's `--to` says, or else the nearest `export` in the docs: its object's, its collections', or the project's.
With neither, it isn't exported. What went where is in its record, to tell a copy that can be replaced from a file that can't.

That's the destination called `local`. The project can have others, by `destinations`: more folders, and buckets, which upload.py sends things to.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from ..shared.destinations import Destination, destinations, wrong_destinations
from ..shared.docs import read
from ..shared.files import digest, git_top, published_in, repo
from ..shared.kept import LOCAL, copies, records, with_copies, write_record
from .upload import pack, send

MARK = re.compile(r"\{(\w*)\}")
MARKS = ("object", "asset", "move")
EXAMPLE = "public/assets/{object}/{asset}"
OWN = Destination(LOCAL)


class Wrong(ValueError):
    """A place that can't be, in words."""


class Taken(Wrong):
    """A file is there that can't be had back. Only the user can say that it may go."""


def finished_name(root, object, name):
    """How a finished file is written down."""
    return (published_in(root) / object / name).relative_to(root).as_posix()


def pattern_of(docs, record, dest=OWN):
    """What says where it goes, and whether that's its own."""
    if dest.id != LOCAL:
        return dest.path, False
    if record.get("to"):
        return record["to"], True
    if waiting(docs, record):
        return None, False
    over = docs.over(docs.object(record["name"].split("/")[0]))
    return next((d.data["export"] for d in reversed(over) if isinstance(d.data.get("export"), str)), destinations(docs)[0].path), False


def waiting(docs, record):
    """Why nothing can say yet where it goes: some collections have a place of their own, and its object's doc isn't written, so it may be in one."""
    doc = docs.object(record["name"].split("/")[0])
    if record.get("to") or copies(record) or doc and any(doc.data.get(key) for key in ("description", "collections", "export")):
        return None
    if not (own := [c.ref for c in docs.of("collection") if c.data.get("export")]):
        return None
    return (f"object:{record['name'].split('/')[0]} has no description yet, and may be in a collection with a place of its own: {', '.join(own)}. "
            f"Write its `description` in its doc, and its `collections` if it's in any. Then: assetcraft export {record['name']}")


def wrong_pattern(text, marks):
    """What's wrong with an `export`, which has to give each asset a place of its own."""
    if odd := [m for m in MARK.findall(text) if m not in MARKS[:2]]:
        return f"has {{{odd[0]}}}, and only {{object}} and {{asset}} mean something in it"
    if left := [m for m in marks if m not in MARK.findall(text)]:
        return f"needs {{{left[0]}}} in it, or several would go to one place, such as {EXAMPLE}"
    return None


def places(root, record, pattern):
    """Where each of its finished files goes: from the project's folder, and the finished file."""
    object, what = record["name"].split("/")
    if pattern.endswith("/") or (root / pattern).is_dir():
        raise Wrong(f"{pattern} is a folder. Say what the file is called too, such as {pattern.rstrip('/')}/{object}-{what}")
    marks, out = MARK.findall(pattern), {}
    if odd := [m for m in marks if m not in MARKS]:
        raise Wrong(f"{pattern} has {{{odd[0]}}}, and only {{object}}, {{asset}} and {{move}} mean something in it")
    if len(record["finished"]) > 1 and not {"move", "asset"} & set(marks):
        raise Wrong(f"It has {len(record['finished'])} files, one for each animation, so put {{move}} in --to, such as art/{object}-{{move}}-{what}.webp")
    for finished in record["finished"]:
        stem, suffix = Path(finished).stem, Path(finished).suffix
        said = {"object": object, "asset": what if "move" in marks else stem, "move": stem.removesuffix(f"-{what}")}
        text = MARK.sub(lambda m, said=said: said[m[1]], pattern)
        have = Path(text).suffix
        if have and have.lower() != suffix:
            raise Wrong(f"{text} has to be a {suffix} file, as {finished} is")
        out[os.path.relpath((root / f"{text}{'' if have else suffix}").resolve(), root)] = finished
    for to in out:
        if not may_go(root, root / to):
            raise Wrong(f"{to} isn't a place in the project's repository, or it's in assetcraft's or git's own folder there")
    return out


def keys_in(dest, record):
    """What each of its finished files is called in a bucket: with what's in it, so that another version is another file."""
    object, out = record["name"].split("/")[0], {}
    for finished, sha1 in record["finished"].items():
        said = {"object": object, "asset": Path(finished).stem}
        out[f"{MARK.sub(lambda m, said=said: said[m[1]], dest.path)}-{sha1[:10]}{Path(finished).suffix}"] = finished
    return out


def may_go(root, path):
    top, path = git_top(root), path.resolve()
    return path.is_relative_to(top) and not {".git", ".assetcraft"} & set(path.relative_to(top).parts)


# docqet:implements rule:hand-changes-not-lost
# docqet:gap gap:uncommitted-version-replaced-silently
def replaceable(root, name, new, before):
    """Never write over something that can't be had back: it's new, it's the one that was put there before, or git has it."""
    path = root / name
    if not path.exists() or digest(path) in (digest(new), before):
        return True
    git = ["git", "-C", str(root)]
    return (subprocess.run([*git, "ls-files", "--error-unmatch", "--", name], capture_output=True).returncode == 0
            and not subprocess.run([*git, "status", "--porcelain", "--", name], capture_output=True, text=True, check=True).stdout)


def exports_of(root, docs, record, dest=OWN):
    """How each of its copies is: `same`, `missing`, `older`, or `changed` in the project itself. And those left where it went before. A bucket isn't
    asked: what went there is written down, and only assetcraft puts things there."""
    if dest.bucket:
        had = copies(record, dest.id)
        return {"to": {key: "same" if had.get(key) == record["finished"][finished] else "older" if had else "missing"
                       for key, finished in keys_in(dest, record).items()}, "left": [], "wrong": None}
    pattern, _ = pattern_of(docs, record, dest)
    try:
        to = places(root, record, pattern) if pattern else {}
    except Wrong as e:
        return {"to": {}, "left": [], "wrong": str(e)}
    had, says = copies(record, dest.id), {}
    for name, finished in to.items():
        now = digest(root / name) if (root / name).is_file() else None
        want = digest(root / finished) if (root / finished).is_file() else None
        says[name] = "missing" if not now else "same" if now == want else "older" if now == had.get(name) else "changed"
    return {"to": says, "left": [p for p in had if p not in to and (root / p).is_file()], "wrong": None}


# docqet:implements rule:assets-never-share-a-place
def plan(root, docs, record, others, made=None, replace=False, dest=OWN):
    """Where its files go, checked, with nothing written yet. `made` has the finished files that aren't in their place yet. With `replace`, it can be
    over a file that can't be had back."""
    pattern, _ = pattern_of(docs, record, dest)
    if not pattern:
        return {}
    to = places(root, record, pattern)
    for other in others:
        if taken := set(to) & {name for those in other.get("exported", {}).values() for name in those}:
            raise Wrong(f"{taken.pop()} is {other['kind']} {other['name']}'s place already")
    for name, finished in to.items():
        if not replace and not replaceable(root, name, (made or {}).get(finished) or root / finished, copies(record, dest.id).get(name)):
            raise Taken(f"{name} is in the project already, and git doesn't have it as it is now, so replacing it would lose it. "
                        "Commit it first, or give another place with --to")
    return to


def copy_out(root, record, to, where=LOCAL):
    """Put the copies there, and write down in the record what went where. Returns those that changed anything. A place that can't be written to is
    `Wrong`, as any other that can't be."""
    had, new = copies(record, where), {}
    changed = []
    for name, finished in to.items():
        path, new[name] = root / name, digest(root / finished)
        if not path.is_file() or digest(path) != new[name]:
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(root / finished, path)
            except OSError as e:
                raise Wrong(f"{name} can't be written: {e.strerror}") from e
            changed.append(name)
    with_copies(record, new | {name: sha1 for name, sha1 in had.items() if name not in new and (root / name).is_file()}, where)
    return changed


def left_over(root, record, to, where=LOCAL):
    return [name for name in copies(record, where) if name not in to]


def with_place(root, docs, record, text):
    """The same record with a place of its own, or without one when that's where the docs have it go anyway."""
    own = {**record, "to": os.path.relpath(Path(text).resolve(), root) + ("/" if text.endswith("/") else "")}
    without = {k: v for k, v in record.items() if k != "to"}
    pattern, _ = pattern_of(docs, without)
    places(root, own, own["to"])  # which says so when it can't be
    try:
        return without if pattern and places(root, without, pattern) == places(root, own, own["to"]) else own
    except Wrong:
        return own


def key_of(record):
    """What tells it from the others: an animation and its sound can share a name."""
    return record["kind"], record["name"]


def wanted(root, docs, texts, kind):
    """The published assets that are meant: all, one by its name, an object's, or a collection's."""
    all = [r for r in records(root) if r["finished"]]
    if not texts:
        return all
    found = []
    for text in texts:
        if text.startswith("collection:"):
            if text not in docs.all:
                sys.exit(f"There's no {text}. There is: {', '.join(d.ref for d in docs.of('collection')) or 'none'}.")
            inside = {o.id for o in docs.of("object") if docs.all[text] in docs.collections_of(o)}
            these = [r for r in all if r["name"].split("/")[0] in inside]
        else:
            name = text.removeprefix("object:").replace("#", "/")
            these = [r for r in all if name in (r["name"], r["name"].split("/")[0]) and kind in (None, r["kind"])]
        found += these or sys.exit(f"Nothing of {text} is published{f' as {kind}' if kind else ''}. `assetcraft list` has what there is.")
    return list({key_of(r): r for r in found}.values())


# docqet:implements capability:copy-published-assets
def export(a):
    """To each destination by itself, so that what's wrong with one keeps nothing from the others."""
    root = repo()
    docs, found = read(root), wanted(root, read(root), a.what, a.kind)
    if a.to and len(found) != 1:
        sys.exit(f"--to is for one asset, and that's {len(found)}. Say which, with --kind if two have one name.")
    if a.replace and len(found) != 1:
        sys.exit(f"--replace is for one asset, and that's {len(found)}. Say which, with --kind if two have one name.")
    if not found:
        sys.exit("Nothing is published yet.")
    local, *others = destinations(docs)
    wrong = []
    for dest in (local, *(d for d in others if not d.bucket)):
        try:
            to_folder(root, docs, dest, found, a, alone=not others)
        except Wrong as e:
            wrong.append(str(e))
    for dest in (d for d in others if d.bucket):
        n, said = send(root, dest, [(r, keys_in(dest, r)) for r in found], sure=a.again)
        packs, unpacked = pack(root, dest, docs, sorted({r["name"].split("/")[0] for r in found})) if dest.packs and not said else (0, None)
        print(f"{dest.id}: {n or 'no'} new file{'s' if n != 1 else ''}" + (f", and {packs} new pack{'s' if packs != 1 else ''} of sounds" if packs else ""))
        if said := said or unpacked:
            wrong.append(f"Not all of it is in {dest.id}: {said}. What's there stays there. To go on: assetcraft export")
    if said := left_out(docs):
        wrong.append(said)
    if wrong:
        sys.exit("\n".join(wrong))


def left_out(docs):
    """What to say of the destinations that nothing goes to, since they aren't right."""
    if docs.project and "destinations" in docs.project.data and list(wrong_destinations(docs)):
        return "Nothing goes to a destination that isn't right in .assetcraft/project.md. `assetcraft validate` says what's wrong"
    return None


def to_folder(root, docs, dest, found, a, alone):
    """Copy them to one of the project's folders. With several destinations, it's no mistake when nothing goes to `local`."""
    own = dest.id == LOCAL  # the only one in which an asset can have a place of its own
    mine = {key_of(r) for r in found}
    others = [r for r in records(root) if key_of(r) not in mine]
    plans, wrong, nowhere, taken = [], [], [], {}
    for n, record in enumerate(found):
        try:
            if gone := [f for f in record["finished"] if not (root / f).is_file()]:
                raise Wrong(f"{', '.join(gone)} isn't there, so there's nothing to copy. {had_back(record)}")
            if a.to and own:
                record = found[n] = with_place(root, docs, record, a.to)
            to = plan(root, docs, record, others, replace=a.replace, dest=dest)
            for name in to:
                if name in taken:
                    raise Wrong(f"{name} is where {taken[name]} goes too")
                taken[name] = record["name"]
            (plans if to else nowhere).append((record, to))
        except Wrong as e:
            wrong.append(f"{record['kind']} {record['name']}: {e}." +
                         (f" If the user would rather lose it: assetcraft export {record['name']} --replace" if isinstance(e, Taken) else ""))
    if wrong:
        raise Wrong("\n".join(wrong) + f"\nNothing was exported{'' if alone else f' to {dest.id}'}.")
    if not plans and alone:
        raise Wrong("\n".join(why) if (why := [w for r, _ in nowhere if (w := waiting(docs, r))]) else
                    f"Nothing says where to. Write `export: {EXAMPLE}` in .assetcraft/project.md, or give one asset its place with --to.")
    n = 0
    for record, to in plans:
        old = left_over(root, record, to, dest.id)
        for name in copy_out(root, record, to, dest.id):
            print("in the project:", name)
            n += 1
        had = copies(record, dest.id)
        for name in [p for p in old if (root / p).is_file()]:
            if digest(root / name) != had[name]:
                print(f"still at {name}, which was changed since it was put there, so that's for you to delete")
                del had[name]
            elif a.yes:
                (root / name).unlink()
                del had[name]
                print("deleted:", name)
            else:
                print(f"still at {name} too, from before. With --yes, that's deleted")
        write_record(root, record)
    same = sum(len(to) for _, to in plans) - n
    if same:
        print(f"{same} {'is' if same == 1 else 'are'} there already, as {'it is' if same == 1 else 'they are'}")
    for why in [w for r, _ in nowhere if (w := waiting(docs, r))]:
        print("not exported:", why)
    if alone and (unsaid := [r["name"] for r, _ in nowhere if not waiting(docs, r)]):
        print("not exported, since nothing says where to:", ", ".join(unsaid))


# docqet:implements capability:copy-published-assets rule:one-place-holds-up-no-other
def to_others(root, docs, record):
    """Send one that was just published to the destinations beside the project's own. It's published whatever comes of that."""
    for dest in destinations(docs)[1:]:
        if dest.bucket:
            _, said = send(root, dest, [(record, keys_in(dest, record))])
        else:
            try:
                copy_out(root, record, plan(root, docs, record, [r for r in records(root) if key_of(r) != key_of(record)], dest=dest), dest.id)
                write_record(root, record)
                said = None
            except Wrong as e:
                said = str(e)
        print(f"NOT in {dest.id}: {said}. To send it: assetcraft export {record['name']}" if said else f"in {dest.id}")
    if said := left_out(docs):
        print(said)


def had_back(record):
    """Where a finished file that isn't here can be had."""
    elsewhere = any(where != LOCAL and those for where, those in record.get("exported", {}).items())
    return "Get it with `assetcraft pull`" if elsewhere else "Git has it, or publish it again"
