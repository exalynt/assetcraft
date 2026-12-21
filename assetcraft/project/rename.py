"""Changes an ID everywhere it's written: in the docs, and for an object, in the scenes' scripts and in its assets' files and folders too."""
import re
import shutil
import sys

import yaml

from ..animation import overlay
from ..animation.takes import WORK
from ..game.made import LOG
from ..scenes.script import ASSET
from ..shared.docs import ID, edited, files, read, value_of
from ..shared.files import HOME, drafts_in, published_in, repo, sources_in


def rename(a):
    root = repo()
    docs = read(root)
    (kind, _, old), (to, _, new) = a.old.rpartition(":"), a.new.rpartition(":")
    kinds = ("collection", "object", "scene")
    if kind not in kinds or to != kind or not ID.fullmatch(new):
        sys.exit("It's the old reference and then the new one, such as: assetcraft rename object:toad object:bog-toad")
    places = folders(root, old) if kind == "object" else []
    if a.old not in docs.all and not places:
        sys.exit(f"There's no {a.old}. There is: {', '.join(d.ref for d in docs.of(kind)) or 'none'}.")
    if a.new in docs.all or kind == "object" and folders(root, new):
        sys.exit(f"There's a {a.new} already.")
    changed = []
    if kind == "object":
        for doc in docs.of("scene"):
            say_in_script(doc, old, new)
    for path in files(root):  # its body too, since a reference is the same wherever it's written
        text = path.read_bytes().decode("utf-8")
        if (now := re.sub(rf"(?<![\w-]){kind}:{old}(?![\w-])", a.new, text)) != text:
            path.write_bytes(now.encode("utf-8"))
            changed.append(path)
    if doc := docs.all.get(a.old):
        def change(text, node):
            id = value_of(node, "id")[1]
            return text[:id.start_mark.index] + new + text[id.end_mark.index:]
        edited(doc.path, change)
        path = doc.path
        if path.stem == old and not (to := path.with_name(f"{new}{path.suffix}")).exists():
            path = path.rename(to)
        changed = [p for p in changed if p != doc.path] + [path]
    for place in places:
        move_assets(place, place.with_name(new), old, new)
    if kind == "object":
        for path in names_in(root):
            say_new(path, old, new)
    print("changed:", ", ".join(str(p.relative_to(root)) for p in changed) or "no docs", *(f"\nmoved: {p.with_name(new)}" for p in places))


def say_in_script(doc, old, new):
    """A scene's script calls an object by its ID, unless it has another there."""
    objects = doc.data.get("objects")
    if not any(isinstance(p, dict) and "id" not in p and (m := ASSET.fullmatch(str(p.get("shows")))) and m[1] == old
               for p in (objects if isinstance(objects, list) else [])):
        return

    def named(node):
        """Each place that has it: what a step does with it, and whatever waits for it, follows it or goes behind it."""
        for step in node.value if isinstance(node, yaml.SequenceNode) else []:
            for who, does in step.value if isinstance(step, yaml.MappingNode) else []:
                if who.value == old:
                    yield who
                for act in does.value if isinstance(does, yaml.SequenceNode) else [does]:
                    for key, value in act.value if isinstance(act, yaml.MappingNode) else []:
                        if key.value in ("after", "follows", "behind") and str(value.value).partition(".")[0] == old:
                            yield value

    def change(text, node):
        script = value_of(node, "script")
        for n in sorted(named(script[1]) if script else [], key=lambda n: n.start_mark.index, reverse=True):
            start, end = n.start_mark.index, n.end_mark.index
            text = text[:start] + text[start:end].replace(old, new, 1) + text[end:]
        return text
    edited(doc.path, change)


def folders(root, object):
    """Where an object's files are: in the repository, and on this computer."""
    places = [drafts_in(root), published_in(root), sources_in(root), WORK / root.name, overlay.WORK / root.name, HOME / "originals" / root.name]
    return [p / object for p in places if (p / object).is_dir()]


def move_assets(old_place, place, old, new):
    shutil.move(old_place, place)
    for path in sorted(place.rglob("*"), reverse=True):
        if path.is_dir() and path.name == old and path.parent.name == "effects":  # an effect's code, kept with what uses it
            path.rename(path.with_name(new))
        elif path.suffix == ".json" and path.parent == place and path.name.startswith(f"{old}-"):  # where an overlay's point is
            path.rename(path.with_name(new + path.name.removeprefix(old)))


def names_in(root):
    """The files that name other assets, which can be another object's."""
    home = [WORK / root.name, overlay.WORK / root.name]
    found = [p for place in home for p in place.rglob("settings.json")]
    found += [p for name in (LOG, "settings.json", "source.json", "*.yaml", "*.yml") for d in (drafts_in(root), sources_in(root)) for p in d.rglob(name)]
    return [p for p in found if p.is_file()]


def say_new(path, old, new):
    """<object>/<asset>, also with .js or @frame after it, and the paths of its folder. A path in the game that looks like it stays."""
    text = path.read_text(encoding="utf-8")
    now = re.sub(rf"(?<![\w./@-]){old}/(?=[a-z0-9-]+(?:\.js|@\d+)?(?![\w./-]))", f"{new}/", text)
    now = re.sub(rf"(\.assetcraft/(?:drafts|published|sources)/|/takes/[^/\"]+/|/overlays/[^/\"]+/){old}/", rf"\g<1>{new}/", now)
    now = re.sub(rf"(?<=effects/){old}/", f"{new}/", now)
    if now != text:
        path.write_text(now, encoding="utf-8")
