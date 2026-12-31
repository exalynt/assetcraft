"""Takes an asset out of the project for good: what's published of it, what it's made from, its drafts, the project's copy, and its entry in the doc.
Or an object, which is its doc and all of that for each of its assets, or a state, or another doc, which have no files of their own."""
import functools
import shutil
import subprocess
import sys
from pathlib import Path

from ..canvas.game import assets_in
from ..game.clean import files_of, remove, show
from ..game.sources import originals
from ..scenes.script import ADD, ASSET, as_list, shown_in
from ..scenes.states import all_states, states_of
from ..shared.destinations import destinations
from ..shared.docs import drop_entry, read, value_of, with_field, write
from ..shared.files import NAME, digest, repo, size, voices_in
from ..shared.kept import copies, line_for, lines_in, own_files, record_file, records
from ..shared.kept import remove as remove_sources
from ..shared.packs import packs_without
from ..shared.rewrite import write_data
from ..sound.layers import layered
from ..sound.voices import saved_in
from .assets import all_of
from .change import parts_in, put, refuse_wrong


def the_asset(objects, text, kind):
    name = text.removeprefix("object:").replace("#", "/")
    if not NAME.fullmatch(name):
        sys.exit(f"{text} isn't an asset, such as troll/tongue.")
    found = [x for o in objects for x in o.assets if x.name == name and kind in (None, x.kind)]
    if len(found) > 1:
        sys.exit(f"{name} is {' and '.join(sorted(str(x.kind) for x in found))}. Say which with --kind.")
    return found[0] if found else sys.exit(f"There's no {name}. `assetcraft list` has what there is.")


# docqet:implements rule:asset-in-use-not-deleted
# docqet:gap gap:overlaid-asset-can-be-deleted
def used_by(root, docs, objects, x):
    """What would be broken without it: the states and scenes that show it, that something follows it in or wears it in, the sequences that play it,
    what takes its colors from it, and what code draws from it."""
    ref = f"object:{x.object}#{x.id}"
    for doc in docs.of("object"):
        for state in states_of(doc):
            pieces = [p for p in (state.pieces if isinstance(state.pieces, list) else []) if isinstance(p, dict)]
            leads = str(pieces[0].get("shows")).partition("#")[0] if pieces else ""
            if any(p.get("shows") == ref or p.get("follows") == x.id and leads == f"object:{x.object}" for p in pieces):
                yield state.ref
    for doc in docs.all.values():
        if any(Path(colors).as_posix() in x.files for colors in doc.refs("colors")):
            yield f"{doc.ref}, which takes its colors from it"
    for doc in docs.of("scene"):
        if x.name in shown_in(doc) or worn_in(doc, x):
            yield doc.ref
    for record in records(root):
        if x.kind == "animation" and x.name in record.get("animations", []):
            yield f"object:{record['name'].replace('/', '#')}, a sequence"
    for a in assets_in(root, objects, docs):
        if a["kind"] == "sequence" and x.name in a["from"]:
            yield f"object:{a['object']}#{a['name']}, a sequence"
    for p in saved_in(voices_in(root)):
        if x.name in layered(p.get("filters", [])):
            yield f"the voice {p['name']}, which layers it"
    for record in records(root):
        if any(x.name in layered(step.get("filters", [])) for step in record.get("recipe", [])):
            yield f"object:{record['name'].replace('/', '#')}, which was made with it layered on it"
        if any(x.name in step.get("uses", []) for step in record.get("recipe", []) if step.get("kind") == "drawn"):
            yield f"object:{record['name'].replace('/', '#')}, which code draws from it"


def worn_in(doc, x):
    """Whether something in the scene wears it, or follows it."""
    objects, script = doc.data.get("objects"), doc.data.get("script")
    placed = [p for p in (objects if isinstance(objects, list) else []) if isinstance(p, dict) and ASSET.fullmatch(str(p.get("shows")))]
    whose = {str(p.get("id") or ASSET.fullmatch(p["shows"])[1]): ASSET.fullmatch(p["shows"])[1] for p in placed}
    acts = [(whose.get(str(p.get("id") or ASSET.fullmatch(p["shows"])[1])), p) for p in placed]
    follows = []
    for step in script if isinstance(script, list) else []:
        for who, does in step.items() if isinstance(step, dict) else []:
            those = [a for a in as_list(does or []) if isinstance(a, dict)]
            acts += [(whose.get(who), a) for a in those]
            follows += [str(a.get("follows")).split(".") for a in those] if who == ADD else []
    return any(object == x.object and x.id in (a.get("wears") or {}) for object, a in acts) \
        or any(len(f) == 2 and whose.get(f[0]) == x.object and f[1] == x.id for f in follows)


def git_lacks(root, paths):
    """Those of these files that git doesn't have as they are now, so that there would be no way back to them."""
    if not paths:
        return []
    names = [str(p.relative_to(root)) for p in paths]
    git = ["git", "-C", str(root)]
    kept = subprocess.run([*git, "ls-files", "-z", "--", *names], capture_output=True, text=True).stdout.split("\0")
    changed = subprocess.run([*git, "diff", "HEAD", "--name-only", "--relative", "-z", "--", *names], capture_output=True, text=True)
    return [n for n in names if n not in kept or changed.returncode or n in changed.stdout.split("\0")]


@functools.lru_cache(maxsize=4)  # for all of an object's assets, one after the other
def lines_in_git(root, folder, commit):
    """The records of an object as they're committed, by kind and name."""
    git = ["git", "-C", str(root)]
    names = subprocess.run([*git, "ls-tree", "--name-only", commit, "--", f"{folder}/"], capture_output=True, text=True).stdout.splitlines()
    found = {}
    for name in names:
        if name.endswith(".jsonl"):
            found |= lines_in(subprocess.run([*git, "show", f"{commit}:./{name}"], capture_output=True, encoding="utf-8").stdout, root / name)
    return found


def git_has(root, record):
    """Whether git has what's written down of an asset as it is now. The file it's in has other assets' too, which can have changed."""
    object, what = record["name"].split("/")
    path = record_file(root, object, record["kind"], what)
    commit = subprocess.run(["git", "-C", str(root), "rev-parse", "-q", "--verify", "HEAD"], capture_output=True, text=True).stdout.strip()
    return bool(commit) and lines_in_git(root, path.parent.relative_to(root).as_posix(), commit).get((record["kind"], what)) == line_for(record)


def plan(root, text, kind=None):
    """What would go with it, and what's in the way."""
    docs, objects = all_of(root)
    x = the_asset(objects, text, kind)
    dests = destinations(docs)
    exported = {name: sha1 for d in dests if not d.bucket for name, sha1 in copies(x.published or {}, d.id).items()}
    there = [root / name for name in exported if (root / name).is_file()]
    ours = [p for p in there if digest(p) == exported[p.relative_to(root).as_posix()]]
    kept = [p for p in (root / name for name in x.files) if p.is_file()] + (own_files(root, x.published) if x.published else [])
    return {"asset": x, "docs": docs, "uses": sorted(set(used_by(root, docs, objects, x))),
            "drafts": files_of(root, x.object, x.kind, x.id) if x.kind else [], "kept": kept, "copies": ours, "changed": [p for p in there if p not in ours],
            "record": [f"{x.kind} {x.name}, as it's written down"] if x.published and not git_has(root, x.published) else [],
            "stays": [d.id for d in dests if d.bucket and copies(x.published or {}, d.id)], "lost": git_lacks(root, [*kept, *ours])}


def told(root, plan):
    """The same in words."""
    x = plan["asset"]
    if plan["drafts"]:
        yield f"its drafts: {show(root, plan['drafts'])}, which git doesn't have"
    if plan["kept"]:
        yield f"what's published, with what it's made from: {', '.join(x.files)}, {size(plan['kept'])}"
    if plan["copies"]:
        yield f"the project's copy: {', '.join(str(p.relative_to(root)) for p in plan['copies'])}"
    if plan["changed"]:
        yield f"not {', '.join(str(p.relative_to(root)) for p in plan['changed'])}, which was changed since it was put there, so that's for you to delete"
    if plan["stays"]:
        yield f"not what's in {' and '.join(plan['stays'])}: assetcraft deletes nothing in a bucket"
    if x.entry:
        yield f"its entry in {plan['docs'].object(x.object).path.relative_to(root)}"
    if plan["lost"] or plan["record"]:
        yield "GIT DOESN'T HAVE all of what's published as it is now, so there would be no way back to it. Commit it first to keep one"


def seen_in(docs, object, id=None):
    """The scenes with this object in them, or with this state of it, and where: from the start, and in which steps of the script, from 1."""
    first = next((s.id for doc in [docs.object(object)] if doc for s in states_of(doc)), None)
    for doc in docs.of("scene"):
        objects, script = doc.data.get("objects"), doc.data.get("script")
        placed = [p for p in (objects if isinstance(objects, list) else []) if isinstance(p, dict) and ASSET.fullmatch(str(p.get("shows")))]
        whose = {str(p.get("id") or ASSET.fullmatch(p["shows"])[1]): ASSET.fullmatch(p["shows"])[1] for p in placed}

        def shows(ref):
            m = ASSET.fullmatch(str(ref))
            return bool(m) and m[1] == object and id in (None, m[2] or first)
        steps = [n for n, step in enumerate(script if isinstance(script, list) else [], 1) if isinstance(step, dict) and any(
            shows(act.get("shows")) if who == ADD else whose.get(who) == object and id in (None, act.get("play"))
            for who, does in step.items() for act in as_list(does or []) if isinstance(act, dict))]
        if (start := any(shows(p["shows"]) for p in placed)) or steps:
            yield {"scene": doc.ref, "name": doc.name, "start": start, "steps": steps}


def in_words(use):
    said = ["from the start"] * use["start"] + [f"in step{'s' if len(use['steps']) > 1 else ''} {', '.join(map(str, use['steps']))}"] * bool(use["steps"])
    return f"{use['scene']}, {' and '.join(said)}"


def delete(a):
    root = repo()
    docs = read(root)
    name = a.asset.removeprefix("object:").replace("#", "/")
    if name in all_states(docs) and "/" in name:
        return delete_state(root, docs, name, a.yes)
    if a.asset in docs.all or name in {o.id for o in all_of(root)[1]}:
        return delete_whole(root, a.asset if a.asset in docs.all else f"object:{name}", a.yes)
    delete_asset(root, a)


def delete_state(root, docs, name, yes):
    """Its assets all stay: a state only says how they go together."""
    object, id = name.split("/")
    if uses := list(seen_in(docs, object, id)):
        sys.exit(f"object:{object}#{id} is used by {'; '.join(map(in_words, uses))}. Have that show something else first. Nothing was deleted.")
    doc = docs.object(object)
    print(f"object:{object}#{id}: it goes from {doc.path.relative_to(root)}, and all of its assets stay")
    if not yes:
        return print("\nNothing was deleted. With --yes, it goes.")
    put(root, docs, doc, doc.data | {"states": [s for s in parts_in(doc, "states") if s.get("id") != id]})
    print("deleted it")


def plan_whole(root, ref):
    """What would go with a doc, and what's in the way. With an object, that's all of its assets too."""
    docs, objects = all_of(root)
    kind, _, id = ref.partition(":")
    doc, own = docs.all.get(ref), next((o for o in objects if kind == "object" and o.id == id), None)
    if kind not in ("collection", "object", "scene") or not doc and not own:
        sys.exit(f"There's no {ref}. `assetcraft list` has what there is.")
    each = [plan(root, x.name, x.kind) for x in own.assets] if own else []
    if kind == "collection":
        uses = [d.ref for d in docs.of("object") if ref in d.refs("collections")]
    else:
        uses = [in_words(use) for use in seen_in(docs, id)] if own else []
        uses += sorted({u for one in each for u in one["uses"] if not u.startswith(("scene:", f"{ref}#", f"{ref},"))})
    return {"ref": ref, "doc": doc, "docs": docs, "each": each, "uses": uses, "lost": git_lacks(root, [
        *([doc.path] if doc else []), *(p for one in each for p in (*one["kept"], *one["copies"]))]) + [r for one in each for r in one["record"]]}


def told_whole(root, plan):
    each = plan["each"]
    if each:
        yield f"its {'asset' if len(each) == 1 else f'{len(each)} assets'}, {', '.join(one['asset'].id for one in each)}, with what they're made from"
    if drafts := [p for one in each for p in one["drafts"]]:
        yield f"their drafts: {show(root, drafts)}, which git doesn't have"
    if copies := [p for one in each for p in one["copies"]]:
        yield f"the project's copies: {', '.join(str(p.relative_to(root)) for p in copies)}"
    if changed := [p for one in each for p in one["changed"]]:
        yield f"not {', '.join(str(p.relative_to(root)) for p in changed)}, changed since it was put there, so that's for you to delete"
    if stays := sorted({id for one in each for id in one["stays"]}):
        yield f"not what's in {' and '.join(stays)}: assetcraft deletes nothing in a bucket"
    if plan["doc"]:
        yield f"its doc, {plan['doc'].path.relative_to(root)}"
    if plan["lost"]:
        yield "GIT DOESN'T HAVE all of it as it is now, so there would be no way back to it. Commit it first to keep one"


# docqet:implements capability:delete-asset rule:nothing-deleted-without-a-yes scope:capability:delete-asset
def delete_whole(root, ref, yes):
    found = plan_whole(root, ref)
    if found["uses"]:
        sys.exit(f"{ref} is used by {'; '.join(found['uses'])}. Take it out of there first. Nothing was deleted.")
    print(f"{ref}:")
    for said in told_whole(root, found):
        print(" ", said)
    if found["each"]:
        print("  Look for it in the project's code too: assetcraft can't tell whether that still loads it")
    if not yes:
        return print("\nNothing was deleted. With --yes, it goes.")
    if found["doc"]:
        refuse_wrong(root, found["docs"], ref, None, found["doc"].path)
    _, stay, _ = remove(root, [p for one in found["each"] for p in one["drafts"]])
    for one in found["each"]:
        remove_kept(root, one)
    if found["doc"]:
        found["doc"].path.unlink()
    for doc in read(root).of("object"):
        for one in found["each"]:
            forget(doc, f"{ref}#{one['asset'].id}")
    print("deleted it" + (f", but for {show(root, stay)}, which another draft is made from" if stay else ""))


# docqet:implements capability:delete-asset rule:nothing-deleted-without-a-yes scope:capability:delete-asset
def delete_asset(root, a):
    found = plan(root, a.asset, a.kind)
    x = found["asset"]
    if found["uses"]:
        sys.exit(f"{x.name} is used by {', '.join(found['uses'])}. Take it out of there first. Nothing was deleted.")
    print(f"{x.name}, {x.type}:")
    for said in told(root, found):
        print(" ", said)
    print("  Look for it in the project's code too: assetcraft can't tell whether that still loads it")
    if not a.yes:
        return print("\nNothing was deleted. With --yes, it goes.")
    _, stay, _ = remove(root, found["drafts"])
    remove_kept(root, found)
    if x.entry:
        doc = found["docs"].object(x.object)
        if (packs := packs_without(doc, x.id)) is not None:
            write_data(doc, doc.data | {"packs": packs})
        drop_entry(doc, x.id)
        for doc in read(root).of("object"):
            forget(doc, f"object:{x.object}#{x.id}")
    print("deleted it" + (f", but for {show(root, stay)}, which another draft is made from" if stay else ""))


def remove_kept(root, plan):
    """What's published of an asset, and the project's copy."""
    x = plan["asset"]
    for path in [*(root / name for name in x.files), *plan["copies"]]:
        path.unlink(missing_ok=True)
    if x.published:
        remove_sources(root, x.published)
        shutil.rmtree(originals(root, x.object, x.id), ignore_errors=True)
        for folder in {(root / name).parent for name in x.files}:
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()


def forget(doc, ref):
    """Take it out of what other assets are said to go with, which only says so and shows nothing."""
    ids = [e["id"] for e in doc.assets if ref in as_list(e.get("with") or [])]
    if not ids:
        return
    left = {e["id"]: [r for r in as_list(e["with"]) if r != ref] for e in doc.assets if e["id"] in ids}

    def change(text, node):
        for e in reversed(value_of(node, "assets")[1].value):
            if (own := value_of(e, "id")) and own[1].value in ids:
                rest = left[own[1].value]
                text = with_field(text, e, "with", f"[{', '.join(rest)}]" if len(rest) > 1 else rest[0] if rest else None)
        return text

    def same(data):
        for e in data["assets"]:
            if isinstance(e, dict) and e.get("id") in ids:
                rest = left[e["id"]]
                e.pop("with")
                e.update({"with": rest if len(rest) > 1 else rest[0]} if rest else {})
    write(doc, change, same)
