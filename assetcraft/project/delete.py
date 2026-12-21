"""Takes an asset out of the project for good: what's published of it, what it's made from, its drafts, the project's copy, and its entry in the doc."""
import shutil
import subprocess
import sys

from ..canvas.game import assets_in
from ..game.clean import files_in, files_of, remove, show
from ..game.sources import home_of, originals, records
from ..scenes.script import ADD, ASSET, as_list, shown_in
from ..scenes.states import states_of
from ..shared.docs import drop_entry, read, value_of, with_field, write
from ..shared.files import NAME, digest, repo, size
from .assets import all_of


def the_asset(objects, text, kind):
    name = text.removeprefix("object:").replace("#", "/")
    if not NAME.fullmatch(name):
        sys.exit(f"{text} isn't an asset, such as troll/tongue.")
    found = [x for o in objects for x in o.assets if x.name == name and kind in (None, x.kind)]
    if len(found) > 1:
        sys.exit(f"{name} is {' and '.join(sorted(str(x.kind) for x in found))}. Say which with --kind.")
    return found[0] if found else sys.exit(f"There's no {name}. `assetcraft list` has what there is.")


def used_by(root, docs, objects, x):
    """What would be broken without it: the states and scenes that show it, that something follows it in or wears it in, and the sequences that play it."""
    ref = f"object:{x.object}#{x.id}"
    for doc in docs.of("object"):
        for state in states_of(doc):
            pieces = [p for p in (state.pieces if isinstance(state.pieces, list) else []) if isinstance(p, dict)]
            leads = str(pieces[0].get("shows")).partition("#")[0] if pieces else ""
            if any(p.get("shows") == ref or p.get("follows") == x.id and leads == f"object:{x.object}" for p in pieces):
                yield state.ref
    for doc in docs.of("scene"):
        if x.name in shown_in(doc) or worn_in(doc, x):
            yield doc.ref
    for _, record in records(root):
        if x.kind == "animation" and x.name in record.get("animations", []):
            yield f"object:{record['name'].replace('/', '#')}, a sequence"
    for a in assets_in(root, objects, docs):
        if a["kind"] == "sequence" and x.name in a["from"]:
            yield f"object:{a['object']}#{a['name']}, a sequence"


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


def plan(root, text, kind=None):
    """What would go with it, and what's in the way."""
    docs, objects = all_of(root)
    x = the_asset(objects, text, kind)
    folder = home_of(root, x.object, x.kind, x.id) if x.published else None
    exported = (x.published or {}).get("exported", {})
    copies = [root / name for name in exported if (root / name).is_file()]
    ours = [p for p in copies if digest(p) == exported[p.relative_to(root).as_posix()]]
    kept = [p for p in (root / name for name in x.files) if p.is_file()] + (files_in([folder]) if folder else [])
    return {"asset": x, "docs": docs, "uses": sorted(set(used_by(root, docs, objects, x))), "folder": folder,
            "drafts": files_of(root, x.object, x.kind, x.id) if x.kind else [], "kept": kept, "copies": ours, "changed": [p for p in copies if p not in ours],
            "lost": git_lacks(root, [*kept, *ours])}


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
    if x.entry:
        yield f"its entry in {plan['docs'].object(x.object).path.relative_to(root)}"
    if plan["lost"]:
        yield "GIT DOESN'T HAVE all of what's published as it is now, so there would be no way back to it. Commit it first to keep one"


def delete(a):
    root = repo()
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
    for path in [*(root / name for name in x.files), *found["copies"]]:
        path.unlink(missing_ok=True)
    if found["folder"]:
        shutil.rmtree(found["folder"])
        shutil.rmtree(originals(root, x.object, x.id), ignore_errors=True)
        for folder in {found["folder"].parent, found["folder"].parent.parent, *((root / name).parent for name in x.files)}:
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
    if x.entry:
        drop_entry(found["docs"].object(x.object), x.id)
        for doc in read(root).of("object"):
            forget(doc, f"object:{x.object}#{x.id}")
    print("deleted it" + (f", but for {show(root, stay)}, which another draft is made from" if stay else ""))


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
