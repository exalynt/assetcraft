"""Every asset of a game, from the docs and from the files: what each is, whose it is, and whether it's a draft or accepted."""
from dataclasses import dataclass, field
from pathlib import Path

from ..animation.takes import WORK, takes
from ..game.made import Item, logged, to_look_at, type_of
from ..game.sources import drafts_of, home_of, originals, records
from ..shared.docs import TYPES_OF, Doc, read, related
from ..shared.files import assets

TO_MAKE = "to make"
STATES = (TO_MAKE, "draft", "accepted")


@dataclass
class Asset:
    object: str
    id: str
    type: str
    kind: str | None = None  # what made it: there can be more of those than types. None when there's nothing of it yet
    entry: dict | None = None  # what its doc says
    drafts: list = field(default_factory=list)
    accepted: dict | None = None  # its source.json

    @property
    def name(self):
        return f"{self.object}/{self.id}"

    @property
    def status(self):
        """What its doc says. Without that, what there is of it."""
        if said := (self.entry or {}).get("status"):
            return said
        return "draft" if self.kind and not self.accepted else "accepted" if self.accepted else TO_MAKE

    @property
    def elsewhere(self):
        """Whether its doc says it's a draft, and no version of that is on this computer, as in a clone: git leaves drafts out."""
        return self.status == "draft" and not self.drafts and (not self.kind or bool(self.accepted))

    @property
    def files(self):
        """The game's, when it's accepted."""
        return list(self.accepted["game"]) if self.accepted else []


@dataclass
class Object:
    id: str
    doc: Doc | None
    assets: list


def versions(root, asset):
    """The drafts to choose from, without the pages they're shown on and the code they're made with."""
    if asset.kind in ("animation", "overlay", "sequence"):
        return [p for p in asset.drafts if not p.stem.endswith("-sheet")]
    log_of = logged(assets(root) / asset.object)
    return [p for p in asset.drafts if not to_look_at(p, log_of) and p.suffix != ".js"]


def all_of(root):
    """The docs, and every object there is, with or without one."""
    docs = read(root)
    folders = [d for place in (assets(root), WORK / root.name) if place.is_dir() for d in place.iterdir() if d.is_dir()]
    ids = {d.id for d in docs.of("object")} | {d.name for d in folders}
    found = [Object(id, docs.object(id), assets_of(root, docs, id)) for id in sorted(ids)]
    return docs, [o for o in found if o.doc or o.assets]


def assets_of(root, docs, id):
    doc, made = docs.object(id), {}
    for (kind, what), paths in drafts_of(root, id).items():
        item = Item(id, kind, what, next((p for p in paths if p.suffix != ".js"), None))
        type = type_of(root, item) if item.path or kind != "picture" else "sprite"
        made[kind, what] = Asset(id, what, type, kind, drafts=paths)
    for folder, record in records(root, id):
        if "to" not in record:  # only kept for a sequence
            continue
        kind, what = record["kind"], folder.name
        steps = record.get("recipe") or [{}]
        type = {"ui": "ui", "repeat": "backdrop"}.get(steps[0].get("kind")) if kind == "picture" else None
        made.setdefault((kind, what), Asset(id, what, type or TYPES_OF[kind][0], kind)).accepted = record
    found = []
    for entry in doc.assets if doc else []:
        said = str(entry.get("type"))
        have = next((a for key, a in made.items() if a.id == entry["id"] and related(said, a.type)), None)
        if have:
            del made[have.kind, have.id]
        found.append(have or Asset(id, entry["id"], said))
        found[-1].entry, found[-1].type = entry, said
    return found + sorted(made.values(), key=lambda a: a.name)


def details(root, asset):
    """All there is to say of one, for `show --json`, `list --json` and the canvas."""
    out = {"ref": f"object:{asset.object}#{asset.id}", "name": asset.name, "type": asset.type, "status": asset.status, "listed": bool(asset.entry)}
    out |= {k: v for k, v in (asset.entry or {}).items() if k in ("description", "with")}
    if asset.drafts:
        out["drafts"] = [str(p.relative_to(root)) for p in versions(root, asset)]
    if asset.elsewhere:
        out["elsewhere"] = True
    if asset.kind == "animation" and asset.drafts:
        out["takes"] = takes(asset.name)
    if asset.accepted:
        folder = home_of(root, asset.object, asset.kind, asset.id)
        out["game"] = asset.files
        out["kept"] = str(folder.relative_to(root))
        out["made"] = [made_with(root, asset, folder, step) for step in asset.accepted.get("recipe", [])]
    return out


def made_with(root, asset, folder, step):
    """One step of how it was made, with where the files it used are now."""
    def now(name):
        if not isinstance(name, str):
            return name
        game = Path(asset.files[0]) if name == asset.accepted.get("file") else None
        if game:
            return str(game)
        place = next((p for p in (folder / name, originals(root, asset.object, asset.id) / name) if p.is_file()), None)
        return (str(place.relative_to(root)) if place.is_relative_to(root) else str(place)) if place else name
    step = {k: v for k, v in step.items() if v not in (None, [], "") and k not in ("what", "kind")} | {"kind": step["kind"]}
    return {k: [now(x) for x in v] if isinstance(v, list) and k in ("from", "refs") else now(v) if k in ("from", "keep_mask", "palette", "on", "code") else v
            for k, v in step.items()}
