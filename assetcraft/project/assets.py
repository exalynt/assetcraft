"""Every asset of a game, from the docs and from the files: what each is, whose it is, and whether it's a draft or published."""
from dataclasses import dataclass, field
from pathlib import Path

from ..animation.takes import takes
from ..game.export import exports_of
from ..game.made import Item, labels, logged, to_look_at, type_of
from ..game.sources import drafts_of, kept_code, originals
from ..scenes.script import KINDS, spot
from ..shared.docs import SOUNDS, TYPES_OF, Doc, read, related
from ..shared.files import HOME, drafts_in, is_file, kept_here, sources_in
from ..shared.kept import records, source_file, sources_of

NOT_PUBLISHED = "not published"
STATUSES = (NOT_PUBLISHED, "draft", "published")


@dataclass
class Asset:
    object: str
    id: str
    type: str
    kind: str | None = None  # what made it: there can be more of those than types. None when there's nothing of it yet
    entry: dict | None = None  # what its doc says
    drafts: list = field(default_factory=list)
    published: dict | None = None  # its record

    @property
    def name(self):
        return f"{self.object}/{self.id}"

    # docqet:implements rule:status-told-by-files
    @property
    def status(self):
        """What the files on this computer say. Drafts of it can be on another one, so with nothing here all that's known is that it isn't published."""
        return "published" if self.published else "draft" if self.kind else NOT_PUBLISHED

    def has(self, status):
        """Whether it's this, for a list of them. One that's published and has newer drafts is among the drafts too."""
        return status in (None, self.status) or status == "draft" and bool(self.drafts)

    @property
    def volume(self):
        """How loud it is in the sound balance, from 0 to 1, wherever it's played. 1 when its doc says nothing."""
        said = (self.entry or {}).get("volume", 1)
        return said if self.type in SOUNDS and KINDS["volume"][0](said) else 1

    @property
    def light(self):
        """Whether it's drawn as light, which is added to what's behind it."""
        return self.type not in SOUNDS and (self.entry or {}).get("light") is True

    @property
    def pivot(self):
        """The place in its own frame that it turns around, when its doc says one."""
        said = (self.entry or {}).get("pivot")
        return said if self.type not in SOUNDS and spot(said) else None

    @property
    def shown(self):
        """What its doc says of how it's shown, for whoever draws it."""
        return ({"light": True} if self.light else {}) | ({"pivot": self.pivot} if self.pivot else {})

    @property
    def files(self):
        """Its finished ones, when it's published."""
        return list(self.published["finished"]) if self.published else []


@dataclass
class Object:
    id: str
    doc: Doc | None
    assets: list


def versions(root, asset):
    """The drafts to choose from, without the pages they're shown on and the code they're made with."""
    if asset.kind in ("animation", "overlay", "sequence"):
        return [p for p in asset.drafts if not p.stem.endswith("-sheet")]
    log_of, made = logged(drafts_in(root) / asset.object), list(labels(drafts_in(root) / asset.object))  # in the order they were made
    found = [p for p in asset.drafts if not to_look_at(p, log_of) and p.suffix != ".js"]
    return sorted(found, key=lambda p: made.index(p.name) if p.name in made else len(made))


def all_of(root):
    """The docs, and every object there is, with or without one."""
    docs = read(root)
    return docs, objects_of(root, docs)


def objects_of(root, docs):
    """Every object that these docs or the files say there is."""
    folders = [d for place in (drafts_in(root), sources_in(root), kept_here("takes", root)) if place.is_dir() for d in place.iterdir() if d.is_dir()]
    ids = {d.id for d in docs.of("object")} | {d.name for d in folders}
    codes = kept_code(root)
    found = [Object(id, docs.object(id), assets_of(root, docs, id, codes)) for id in sorted(ids)]
    return [o for o in found if o.doc or o.assets]


def assets_of(root, docs, id, codes=None):
    doc, made = docs.object(id), {}
    for (kind, what), paths in drafts_of(root, id, codes).items():
        item = Item(id, kind, what, next((p for p in paths if p.suffix != ".js"), None))
        type = type_of(root, item) if item.path or kind != "picture" else "sprite"
        made[kind, what] = Asset(id, what, type, kind, drafts=paths)
    for record in records(root, id):
        if not record["finished"]:  # only kept for a sequence
            continue
        kind, what = record["kind"], record["name"].split("/")[1]
        steps = record.get("recipe") or [{}]
        type = steps[0].get("type") or {"ui": "ui", "repeat": "backdrop"}.get(steps[0].get("kind")) if kind == "picture" else None
        made.setdefault((kind, what), Asset(id, what, type or TYPES_OF[kind][0], kind)).published = record
    found = []
    for entry in doc.assets if doc else []:
        said = str(entry.get("type"))
        have = next((a for key, a in made.items() if a.id == entry["id"] and related(said, a.type)), None)
        if have:
            del made[have.kind, have.id]
        found.append(have or Asset(id, entry["id"], said))
        found[-1].entry, found[-1].type = entry, said
    return found + sorted(made.values(), key=lambda a: a.name)


def details(root, docs, asset):
    """All there is to say of one, for `show --json`, `list --json` and the canvas."""
    out = {"ref": f"object:{asset.object}#{asset.id}", "name": asset.name, "type": asset.type, "status": asset.status, "listed": bool(asset.entry)}
    out |= {k: v for k, v in (asset.entry or {}).items() if k in ("description", "with", "volume", "light", "pivot")}
    if asset.drafts:
        out["drafts"] = [str(p.relative_to(root)) for p in versions(root, asset)]
        if asset.kind not in ("animation", "overlay", "sequence"):  # there's only one draft of those at a time
            names = labels(drafts_in(root) / asset.object)
            out["labels"] = {d: names[Path(d).name] for d in out["drafts"] if Path(d).name in names}
    if asset.kind == "animation" and asset.drafts:
        out["takes"] = takes(asset.name)
    if asset.published:
        out["finished"] = asset.files
        out["exported"] = exports_of(root, docs, asset.published)["to"]
        out["kept"] = str(sources_of(root, asset.published).relative_to(root))
        out["made"] = [made_with(root, asset, step) for step in asset.published.get("recipe", [])]
        if over := (asset.published.get("recipe") or [{}])[0].get("over") or asset.published.get("over"):
            out["over"] = f"{asset.object}/{over}"
    return out


def made_with(root, asset, step):
    """One step of how it was made, with where the files it used are now."""
    def now(name):
        if not isinstance(name, str):
            return name
        if name == asset.published.get("file"):
            return asset.files[0]
        before = HOME / "originals" / root.name / asset.object / asset.id  # where they were kept before 0.4.0
        place = next((p for p in (source_file(root, asset.published, name), originals(root, asset.object, asset.id) / name, before / name) if is_file(p)), None)
        return (str(place.relative_to(root)) if place.is_relative_to(root) else str(place)) if place else name
    step = {k: v for k, v in step.items() if v not in (None, [], "") and k not in ("what", "kind")} | {"kind": step["kind"]}
    return {k: [now(x) for x in v] if isinstance(v, list) and k in ("from", "refs") else now(v) if k in ("from", "keep_mask", "palette", "on", "code") else v
            for k, v in step.items()}
