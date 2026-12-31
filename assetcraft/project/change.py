"""Starts a doc, a state or an asset's entry, and changes what one says, with the rest of its file as it was. The canvas runs these
for whatever isn't tuning a piece.

What would break something is never written: everything that shows what's changed is worked out first, as `assetcraft validate` does.
"""
import sys

import yaml

from ..scenes.scene import the_state
from ..scenes.script import ASSET
from ..shared.docs import ID, Doc, Docs, new_doc, read
from ..shared.files import repo
from ..shared.rewrite import write_data
from .assets import objects_of
from .validate import wrong_said

KINDS = ("collection", "object", "scene")
PARTS = ("assets", "states")
OURS = ("assetcraft", "id")  # what a doc is, which `rename` changes


def fields(text):
    """What's to be said, in YAML, which JSON is too."""
    try:
        said = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise ValueError(f"it isn't YAML: {getattr(e, 'problem', None) or e}") from None
    if not isinstance(said, dict) or not all(isinstance(k, str) for k in said):
        raise ValueError("it has to be fields, such as '{description: It hops.}'")
    return said


# docqet:implements capability:describe-project
def new(a):
    root = repo()
    docs, (kind, _, id) = read(root), a.what.partition(":")
    if a.what in docs.all:
        sys.exit(f"{a.what} is there already. To change it: assetcraft change {a.what}")
    if odd := [k for k in a.says if k in OURS]:
        sys.exit(f"`{odd[0]}` is in {a.what} already, so leave it out.")
    if kind == "object" and "#" in id:
        return new_part(root, docs, a)
    if kind not in KINDS or not ID.fullmatch(id):
        sys.exit("It's what to start, such as object:toad, scene:pond, collection:swamp, or object:toad#croaking for a state.")
    if a.at:
        sys.exit("--at is for a state.")
    says = {"assetcraft": kind, "id": id, "name": id.replace("-", " ").capitalize()} | {k: v for k, v in a.says.items() if v is not None}
    refuse_wrong(root, docs, a.what, says, root / ".assetcraft" / "new.md")
    path = new_doc(root, kind, id)
    if not write_data(Doc(path, kind, {}), says):
        path.unlink()
        sys.exit(1)
    print(f"started {path.relative_to(root)}")


def new_part(root, docs, a):
    """A state, or with a `type`, an asset that there's nothing of yet, which only says what it should be."""
    object, _, id = a.what.partition("#")
    doc = docs.all.get(object) or sys.exit(f"There's no {object}, or it has no doc. To start it: assetcraft new {object}")
    if not ID.fullmatch(id):
        sys.exit(f"{id or 'nothing'} can't be its ID, which is lowercase words joined by hyphens, such as croaking.")
    if id in [s.get("id") for key in PARTS for s in parts_in(doc, key)]:
        sys.exit(f"{a.what} is there already. To change it: assetcraft change {a.what}")
    key = "assets" if "type" in a.says else "states"
    if a.at and key == "assets":
        sys.exit("--at is for a state.")
    listed = parts_in(doc, key)
    listed.insert(place(a.at, len(listed) + 1), {"id": id} | {k: v for k, v in a.says.items() if v is not None})
    put(root, docs, doc, doc.data | {key: listed})
    print(f"{doc.path.relative_to(root)}: {id} is one of its {key}")


# docqet:implements capability:describe-project
def change(a):
    root = repo()
    docs = read(root)
    if odd := [k for k in a.says if k in OURS]:
        sys.exit(f"`{odd[0]}` isn't changed with this. For another ID: assetcraft rename {a.what} <new>")
    if a.what in docs.all:
        if a.at:
            sys.exit("--at is for a state.")
        doc = docs.all[a.what]
        put(root, docs, doc, with_said(doc.data, a.says))
    else:
        if not ASSET.fullmatch(a.what) or "#" not in a.what:
            sys.exit(f"There's no {a.what}. There is: {', '.join(docs.all) or 'nothing'}. A state is such as object:toad#croaking.")
        object, _, id = a.what.partition("#")
        doc = docs.all.get(object)
        key = "assets" if doc and id in [e["id"] for e in doc.assets] else "states"
        if key == "states":
            the_state(docs, a.what)  # or it says which there are
        elif a.at:
            sys.exit("--at is for a state.")
        listed = parts_in(doc, key)
        n = next(n for n, s in enumerate(listed) if s.get("id") == id)
        now = with_said(listed.pop(n), a.says)
        listed.insert(place(a.at, len(listed) + 1) if a.at else n, now)
        put(root, docs, doc, doc.data | {key: listed})
    print(f"changed {a.what}, in {doc.path.relative_to(root)}")


def with_said(data, says):
    """With these fields too, each where it was. One that's null is taken out."""
    return {k: v for k, v in (data | says).items() if v is not None or k not in says}


def parts_in(doc, key):
    """Its states, or the entries of its assets."""
    listed = doc.data.get(key) or []
    if not isinstance(listed, list) or not all(isinstance(s, dict) for s in listed):
        sys.exit(f"`{key}` in {doc.ref} isn't right. `assetcraft validate` says why.")
    return list(listed)


def place(at, most):
    """Where the first is 1 for whoever asks."""
    if at is None:
        return most - 1
    if not 1 <= at <= most:
        sys.exit(f"--at is from 1 to {most}.")
    return at - 1


def put(root, docs, doc, data):
    """Write what a doc says now, unless that breaks something."""
    data = {k: v for k, v in data.items() if v != [] or k not in PARTS}
    refuse_wrong(root, docs, doc.ref, data, doc.path)
    if not write_data(doc, data):
        sys.exit(1)


def refuse_wrong(root, docs, ref, data, path):
    """Stop when anything in the project would be wrong with this that isn't already. With no data, it's for taking the doc out."""
    all = {k: d for k, d in docs.all.items() if k != ref} | ({ref: Doc(path, ref.partition(":")[0], data)} if data else {})
    refuse_broken(root, docs, Docs(root, {k: all[k] for k in [*docs.all, ref] if k in all}, docs.wrong), path)


# docqet:implements rule:breaking-change-refused
def refuse_broken(root, docs, then, path=None):
    """The same for any number of docs, with what they'd all say `then`. What's wrong in the one at `path` is said without its name."""
    before = wrong_said(root, docs, objects_of(root, docs))
    if wrong := [one for one in wrong_said(root, then, objects_of(root, then)) if one not in before]:
        where, says = wrong[0]
        sys.exit(f"{says if where == path else f'{where.stem}: {says}'}\nNothing was written.")
