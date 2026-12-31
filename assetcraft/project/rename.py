"""Changes an ID everywhere it's written: in the docs, and for an object, in the scenes' scripts and in its assets' files and folders too.
A state's is only in the docs."""
import re
import shutil
import sys

import yaml

from ..game.made import LOG
from ..scenes.script import ASSET
from ..scenes.states import states_of
from ..shared.docs import ID, edited, files, read, value_of
from ..shared.files import drafts_in, kept_here, published_in, repo, sources_in, voices_in
from ..shared.kept import named_again, naming


# docqet:implements capability:rename-in-project
def rename(a):
    root = repo()
    docs = read(root)
    if "#" in a.old:
        return rename_state(root, docs, a.old, a.new)
    (kind, _, old), (to, _, new) = a.old.rpartition(":"), a.new.rpartition(":")
    kinds = ("collection", "object", "scene")
    if kind not in kinds or to != kind or not ID.fullmatch(new):
        sys.exit("It's the old reference and then the new one, such as: assetcraft rename object:toad object:bog-toad")
    places = folders(root, old) if kind == "object" else []
    if a.old not in docs.all and not places:
        sys.exit(f"There's no {a.old}. There is: {', '.join(d.ref for d in docs.of(kind)) or 'none'}.")
    if a.new in docs.all or kind == "object" and folders(root, new):
        sys.exit(f"There's a {a.new} already.")
    if kind == "object":
        for doc in docs.of("scene"):
            say_in_script(doc, old, new)
    changed = say_new_ref(root, a.old, a.new)
    if kind == "object":  # and where its files are, such as a picture that something takes its colors from
        changed = sorted({*changed, *say_in_docs(root, rf"(?<![\w./-])(\.assetcraft/(?:drafts|published|sources)/){old}/", rf"\g<1>{new}/")})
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
        named_again(root, [path for path in names_in(root) if say_new(path, old, new)])
    print("changed:", ", ".join(str(p.relative_to(root)) for p in changed) or "no docs", *(f"\nmoved: {p.with_name(new)}" for p in places))


def say_new_ref(root, old, new):
    """A reference is the same wherever it's written. Returns the docs that had it."""
    return say_in_docs(root, rf"(?<![\w-]){old}(?![\w-])", new)


def say_in_docs(root, pattern, new):
    """In every doc, its body too. Returns those that had it."""
    changed = []
    for path in files(root):
        text = path.read_bytes().decode("utf-8")
        if (now := re.sub(pattern, new, text)) != text:
            path.write_bytes(now.encode("utf-8"))
            changed.append(path)
    return changed


# docqet:implements capability:rename-in-project
# docqet:gap gap:asset-cannot-be-renamed
def rename_state(root, docs, old, new):
    (object, _, was), (to, _, id) = old.partition("#"), new.partition("#")
    doc = docs.all.get(object)
    states = [s.id for s in states_of(doc)] if doc else []
    if was not in states:
        there = f"There is: {', '.join(f'{object}#{s}' for s in states) or 'none'}." if doc else f"There's no {object}."
        sys.exit(f"There's no state {old}. {there} An asset's ID can't be changed with this.")
    if to != object or not ID.fullmatch(id):
        sys.exit(f"It's the old name and then the new one, of the same object, such as: assetcraft rename {old} {object}#croaking")
    if id in states or id in [e["id"] for e in doc.assets]:
        sys.exit(f"{object} has {'a state' if id in states else 'an asset'} called {id} already.")

    def change(text, node):
        listed = value_of(node, "states")[1].value
        said = next(v[1] for s in listed if (v := value_of(s, "id")) and v[1].value == was)
        return text[:said.start_mark.index] + id + text[said.end_mark.index:]
    edited(doc.path, change)
    changed = {doc.path, *say_new_ref(root, old, new)}
    for scene in docs.of("scene"):
        if play_in_script(scene, object.removeprefix("object:"), was, id):
            changed.add(scene.path)
    print("changed:", ", ".join(str(p.relative_to(root)) for p in sorted(changed)))


def play_in_script(doc, object, old, new):
    """Where a scene's script has an object play the state. Says whether it did."""
    objects = doc.data.get("objects")
    placed = [(p, m[1]) for p in (objects if isinstance(objects, list) else []) if isinstance(p, dict) and (m := ASSET.fullmatch(str(p.get("shows"))))]
    its = {str(p.get("id") or whose) for p, whose in placed if whose == object}

    def change(text, node):
        script, found = value_of(node, "script"), []
        for step in script[1].value if script and isinstance(script[1], yaml.SequenceNode) else []:
            for who, does in step.value if isinstance(step, yaml.MappingNode) else []:
                for act in (does.value if isinstance(does, yaml.SequenceNode) else [does]) if who.value in its else []:
                    if (play := value_of(act, "play")) and play[1].value == old:
                        found.append(play[1])
        for n in reversed(found):
            text = text[:n.start_mark.index] + new + text[n.end_mark.index:]
        return text
    before = doc.path.read_bytes()
    edited(doc.path, change)
    return doc.path.read_bytes() != before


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
    places = [drafts_in(root), published_in(root), sources_in(root), *(kept_here(kind, root) for kind in ("takes", "overlays", "originals", "touchups"))]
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
    home = [kept_here("takes", root), kept_here("overlays", root)]
    found = [p for place in home for p in place.rglob("settings.json")]
    found += [p for name in (LOG, "settings.json", "*.yaml", "*.yml", "*.py") for p in drafts_in(root).rglob(name)] + naming(root)
    found += sorted(voices_in(root).glob("*.json"))  # a voice's filters can layer a sound
    return [p for p in found if p.is_file()]


def say_new(path, old, new):
    """<object>/<asset>, also with .js or @frame after it, and the paths of its folder. A path in the game that looks like it stays.
    Says whether there was any."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".py":  # code that draws, where only a name in quotes is one, and toad/size can be a sum
        now = re.sub(rf"""(?<=["']){old}/(?=[a-z0-9-]+["'])""", f"{new}/", text)
        if now != text:
            path.write_text(now, encoding="utf-8")
        return now != text
    now = re.sub(rf"(?<![\w./@-]){old}/(?=[a-z0-9-]+(?:\.js|@\d+)?(?![\w./-]))", f"{new}/", text)
    now = re.sub(rf"(\.assetcraft/(?:drafts|published|sources)/|/takes/[^/\"]+/|/overlays/[^/\"]+/){old}/", rf"\g<1>{new}/", now)
    now = re.sub(rf"(?<=effects/){old}/", f"{new}/", now)
    if now != text:
        path.write_text(now, encoding="utf-8")
    return now != text
