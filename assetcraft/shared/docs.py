"""The game's docs: the project, collections, objects and scenes that the Markdown in .assetcraft/ describes (see docs/format.md).

What a file is, is in its frontmatter: `assetcraft: object` and its `id`, but for the project, which there's one of. Where it is and what
it's called say nothing. People and agents write them. The only things written here are an asset's entry when it has none, an ID that's
renamed, the voice that an object's first published line is in, where what's in a scene stands, where and when a state's pieces come on, and
how loud each sound is in the sound balance.
"""
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

TYPES = ("sprite", "animation", "effect", "backdrop", "ui", "sfx", "music", "voice")
SOUNDS = ("sfx", "music", "voice")  # the types that have a volume in the sound balance
STYLE = ("theme", "look", "colors", "move", "sound", "music", "never")  # what any doc can say of all that belongs to it
FIELDS = {"project": ("export", "manifest", "destinations"), "collection": ("export",),
          "object": ("collections", "export", "voice", "packs", "assets", "states"),
          "scene": ("size", "repeat", "objects", "script")}
ENTRY = ("id", "type", "description", "with", "cues", "volume", "light", "pivot")
NOT_DOCS = ("drafts", "published", "sources")  # the folders in .assetcraft/ that are assetcraft's own
FOLDERS = {"collection": "collections", "object": "objects", "scene": "scenes"}  # where one is put when it's made here
# What each kind of file that's made can be called. The first is what it's taken for, unless its doc says.
TYPES_OF = {"animation": ("animation",), "overlay": ("animation",), "sequence": ("animation",), "picture": ("sprite", "backdrop", "ui"),
            "effect": ("effect",), "sfx": ("sfx",), "music": ("music",), "voice": ("voice",), "sound": ("sfx", "music", "voice")}

# What prompts.jsonl calls the ways a picture is made. The others are called what they are.
LOGGED = dict.fromkeys(("image", "pixelate", "cutout", "touchup", "cut", "repeat", "scroll", "ui", "damage", "added", "drawn", "recolor"), "picture")

ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
HEX = re.compile(r"#[0-9a-fA-F]{6}")
LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)  # the same, in C where PyYAML has libyaml: a game's docs are read again whenever anything changes
FRONT = re.compile(r"\A\ufeff?---[ \t]*\r?\n(.*?)^---[ \t]*\r?$", re.S | re.M)


@dataclass
class Doc:
    path: Path
    type: str
    data: dict
    body: str = ""

    @property
    def id(self):
        return self.data["id"] if self.type != "project" else "project"

    @property
    def name(self):
        return str(self.data.get("name") or self.id)

    @property
    def ref(self):
        return f"{self.type}:{self.id}" if self.type != "project" else "project"

    @property
    def assets(self):
        """Its entries, but for any that `validate` says is wrong."""
        listed = self.data.get("assets")
        return [e for e in listed if isinstance(e, dict) and isinstance(e.get("id"), str)] if isinstance(listed, list) else []

    def refs(self, key):
        value = self.data.get(key)
        return [v for v in (value if isinstance(value, list) else [value]) if isinstance(v, str)]


@dataclass
class Docs:
    root: Path
    all: dict = field(default_factory=dict)  # by reference
    wrong: list = field(default_factory=list)  # (path, what's wrong with it)

    def of(self, type):
        return [d for d in self.all.values() if d.type == type]

    def object(self, id):
        return self.all.get(f"object:{id}")

    @property
    def project(self):
        return self.all.get("project")

    def collections_of(self, doc):
        """Those it's in, in the order that it names them."""
        return [c for ref in (doc.refs("collections") if doc else []) if (c := self.all.get(ref)) and c.type == "collection"]

    # docqet:implements rule:nearer-adds-to-wider
    def over(self, doc):
        """All that says how an object looks, moves and sounds, from the widest to the nearest: the project, its collections, and itself."""
        return [d for d in (self.project, *self.collections_of(doc), doc) if d]


def files(root):
    """Every Markdown file in .assetcraft/, but for what's among the assets' own files."""
    home = root / ".assetcraft"
    return sorted(p for p in home.rglob("*.md") if p.is_file() and p.relative_to(home).parts[0] not in NOT_DOCS)


def read(root):
    """All of the game's docs. One that can't be read is in `wrong`, and the rest still count."""
    docs = Docs(root)
    for path in files(root):
        text = path.read_text(encoding="utf-8")
        front = FRONT.match(text)
        if not front or not re.search(r"^assetcraft[ \t]*:", front[1], re.M):
            continue  # a Markdown file of some other kind
        try:
            data = yaml.load(front[1], Loader=LOADER)
        except yaml.YAMLError as e:
            mark = getattr(e, "problem_mark", None)
            docs.wrong.append((path, f"its frontmatter isn't YAML: {getattr(e, 'problem', None) or e}" + (f", in line {mark.line + 2}" if mark else "")))
            continue
        kind, id = data.get("assetcraft"), data.get("id")
        if kind not in FIELDS:
            docs.wrong.append((path, f"`assetcraft: {kind}` isn't one of {', '.join(FIELDS)}"))
        elif kind == "project":
            if docs.project:
                docs.wrong.append((path, f"{docs.project.path.relative_to(root)} is the project already. There's only one"))
            else:
                docs.all["project"] = Doc(path, kind, data, text[front.end():].strip())
        elif not isinstance(id, str) or not ID.fullmatch(id):
            docs.wrong.append((path, f"its `id` has to be lowercase words joined by hyphens, such as bog-toad, and it's {id!r}"))
        elif (first := docs.all.get(f"{kind}:{id}")):
            docs.wrong.append((path, f"{kind}:{id} is {first.path.relative_to(root)} already. Two docs of a type can't have one ID"))
        else:
            docs.all[f"{kind}:{id}"] = Doc(path, kind, data, text[front.end():].strip())
    return docs


# ---------------------------------------------------------------- writing

def edited(path, change):
    """Change the frontmatter's text with `change`, which is given it and its YAML nodes. The rest of the file stays as it is."""
    text = path.read_bytes().decode("utf-8")
    front = FRONT.match(text)
    new = change(front[1], yaml.compose(front[1]))
    path.write_bytes((text[:front.start(1)] + new + text[front.end(1):]).encode("utf-8"))


def value_of(node, key):
    return next(((k, v) for k, v in node.value if k.value == key), None) if isinstance(node, yaml.MappingNode) else None


def line_end(text, at):
    end = text.find("\n", at)
    return len(text) if end < 0 else end


def true_end(text, node):
    """Where what it says ends. A block's own end is where the next thing starts, after any comments between them."""
    if isinstance(node, (yaml.MappingNode, yaml.SequenceNode)) and node.value and not node.flow_style:
        last = node.value[-1]
        return true_end(text, last[1] if isinstance(last, tuple) else last)
    return len(text[:node.end_mark.index].rstrip())


def with_field(text, node, key, new):
    """A mapping with another value for this key, in the way it's written, or without it when that's None. It's put after the first when it's new."""
    if have := value_of(node, key):
        start, end = have[1].start_mark.index, true_end(text, have[1])
        if new is None:
            return without(text, [(k.start_mark.index, true_end(text, v)) for k, v in node.value], node.value.index(have), node.flow_style)
        if isinstance(have[1], (yaml.MappingNode, yaml.SequenceNode)) and not have[1].flow_style:  # over several lines
            return text[:start].rstrip() + f" {new}" + text[end:]
        return text[:start] + new + text[end:]
    if new is None:
        return text
    first, value = node.value[0]
    end = true_end(text, value)
    if node.flow_style:
        return text[:end] + f", {key}: {new}" + text[end:]
    end = line_end(text, end)
    return text[:end] + "\n" + " " * first.start_mark.column + f"{key}: {new}" + text[end:]


def without(text, places, n, flow):
    """Take out one of the things in a mapping or a list, which are at these places."""
    start, end = places[n]
    if flow or n == 0 and len(places) > 1:  # the first of a block is often in one line with the dash before it
        return text[:start] + text[places[1][0]:] if n == 0 and len(places) > 1 else text[:places[n - 1][1] if n else start] + text[end:]
    return text[:text.rfind("\n", 0, start) + 1] + text[line_end(text, end) + 1:]


def drop_entry(doc, id):
    """Take an asset out of its doc."""
    def change(text, node):
        key, listed = value_of(node, "assets")
        n = next(n for n, e in enumerate(listed.value) if (own := value_of(e, "id")) and own[1].value == id)
        if len(listed.value) == 1:
            return with_field(text, node, "assets", None)
        return without(text, [(e.start_mark.index, true_end(text, e)) for e in listed.value], n, listed.flow_style)

    def same(data):
        data["assets"] = [e for e in data["assets"] if not (isinstance(e, dict) and e.get("id") == id)]
        if not data["assets"]:
            del data["assets"]
    return write(doc, change, same)


def entry_of(doc, id, type=None):
    """Its entry for the asset with that ID. With a type, only one that could be it: a sound isn't the animation of that name."""
    return next((e for e in doc.assets if e["id"] == id and (not type or related(e.get("type"), type))), None) if doc else None


def related(a, b):
    return a == b or any(a in types and b in types for types in TYPES_OF.values())


def add_entry(doc, id, type):
    """An asset that its doc doesn't have yet."""
    new = {"id": id, "type": type}

    def change(text, node):
        have = value_of(node, "assets")
        if have and isinstance(have[1], yaml.SequenceNode) and have[1].value and not have[1].flow_style:
            last, dash = have[1].value[-1], " " * have[1].start_mark.column
            # A block's end is where what's after it starts, so go back to the end of the last thing in it.
            at = len(text[:last.end_mark.index].rstrip()) if last.end_mark.index < len(text) else len(text.rstrip())
            return text[:at] + f"\n{dash}- id: {id}\n{dash}  type: {type}" + text[at:]
        lines = f"assets:\n  - id: {id}\n    type: {type}\n"
        if not have:
            return text + ("" if text.endswith("\n") else "\n") + lines
        if have[1].value:  # a list in brackets
            at = have[1].end_mark.index - 1
            return text[:at].rstrip() + f", {{id: {id}, type: {type}}}" + text[at:]
        return text[:have[0].start_mark.index] + lines + text[line_end(text, have[1].end_mark.index) + 1:]

    write(doc, change, lambda data: data.__setitem__("assets", [*(data.get("assets") or []), new]))


def write(doc, change, same):
    """Make the change in the text, so that comments and layout stay, and check that it's the change that was meant."""
    before = doc.path.read_bytes()
    wanted, had = (yaml.safe_load(FRONT.match(before.decode("utf-8"))[1]) for _ in range(2))
    same(wanted)
    edited(doc.path, change)
    front = FRONT.match(doc.path.read_text(encoding="utf-8"))
    try:
        now = yaml.safe_load(front[1]) if front else None
    except yaml.YAMLError:
        now = None
    if now != wanted:
        doc.path.write_bytes(before)
        said = next((f"{k}: {wanted[k]}" for k in ("assets", "objects", "states") if k in wanted and wanted[k] != had.get(k)), wanted)
        print(f"note: {doc.path} couldn't be changed without harming it, so write this in it: {said}", file=sys.stderr)
        return False
    doc.data = now
    return True


def new_doc(root, type, id, name=None, more=""):
    """Start a doc in the usual place for its type. Its description is for someone who knows the game to write."""
    path = root / ".assetcraft" / (f"{FOLDERS[type]}/{id}.md" if type != "project" else "project.md")
    if path.exists():
        sys.exit(f"{path.relative_to(root)} is there already, and isn't {f'{type}:{id}' if type != 'project' else 'the project'}.")
    path.parent.mkdir(parents=True, exist_ok=True)
    name = name or id.replace("-", " ").capitalize()
    path.write_text(f"---\nassetcraft: {type}\n" + (f"id: {id}\n" if type != "project" else "") +
                    f"name: {yaml.safe_dump(name, width=1000).removesuffix('...' + chr(10)).strip()}\ndescription:\n{more}---\n", encoding="utf-8")
    return path


def list_in_doc(root, object, id, type):
    """See that an asset that's published is in its object's doc. An object with no doc gets one, since that's the place for it."""
    doc = read(root).object(object)
    if not doc:
        path = root / ".assetcraft" / FOLDERS["object"] / f"{object}.md"
        if path.exists():
            return print(f"note: {path.relative_to(root)} can't be read as object:{object}, so {id} isn't in it. Run: assetcraft validate")
        path = new_doc(root, "object", object)
        inside = [d.ref for d in read(root).of("collection")]
        print(f"its doc: {path.relative_to(root)}. Say in its description what it is" +
              (f", and in `collections` which it's in, if any: {', '.join(inside)}" if inside else ""))
        doc = read(root).object(object)
    if entry_of(doc, id, type):
        return
    if other := entry_of(doc, id):
        return print(f"note: object:{object}#{id} is {a(other.get('type'))} in {doc.path.relative_to(root)}, so this {type} isn't in it, nor in a manifest. "
                     f"Give it a name of its own, such as {id}-{type}")
    add_entry(doc, id, type)


def a(word):
    return f"{'an' if str(word)[:1] in 'aeiou' else 'a'} {word}"
