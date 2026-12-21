"""The game's docs: the collections, groups, objects and scenes that the Markdown in .assetcraft/ describes (see docs/format.md).

What a file is, is in its frontmatter: `assetcraft: object` and its `id`. Where it is and what it's called say nothing. People and agents
write them. The only things written here are an asset's `status`, its entry when it has none, an ID that's renamed, and where
what's in a scene stands.
"""
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

TYPES = ("sprite", "animation", "effect", "backdrop", "ui", "sfx", "music", "voice")
STATUSES = ("draft", "accepted")
STYLE = ("theme", "look", "colors", "move", "sound", "music", "never")  # what any doc can say of all that belongs to it
FIELDS = {"collection": (), "group": ("kind", "within"), "object": ("within", "groups", "assets", "states"),
          "scene": ("within", "size", "repeat", "objects", "script")}
ENTRY = ("id", "type", "status", "description", "with", "cues")
FOLDERS = {"collection": "collections", "group": "groups", "object": "objects", "scene": "scenes"}  # where one is put when it's made here
# What each kind of file that's made can be called. The first is what it's taken for, unless its doc says.
TYPES_OF = {"animation": ("animation",), "overlay": ("animation",), "sequence": ("animation",), "picture": ("sprite", "backdrop", "ui"),
            "effect": ("effect",), "sfx": ("sfx",), "music": ("music",), "voice": ("voice",), "sound": ("sfx", "music", "voice")}

# What prompts.jsonl calls the ways a picture is made, and what it called a sequence before. The others are called what they are.
LOGGED = dict.fromkeys(("image", "pixelate", "cutout", "cut", "repeat", "scroll", "ui"), "picture") | {"scene": "sequence"}

ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
HEX = re.compile(r"#[0-9a-fA-F]{6}")
FRONT = re.compile(r"\A\ufeff?---[ \t]*\r?\n(.*?)^---[ \t]*\r?$", re.S | re.M)


@dataclass
class Doc:
    path: Path
    type: str
    data: dict
    body: str = ""

    @property
    def id(self):
        return self.data["id"]

    @property
    def name(self):
        return str(self.data.get("name") or self.id)

    @property
    def ref(self):
        return f"{self.type}:{self.id}"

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

    def collection_of(self, doc):
        """The one it's in. Without saying, that's the only one there is."""
        if doc and doc.data.get("within"):
            return self.all.get(doc.data["within"]) if isinstance(doc.data["within"], str) else None
        only = self.of("collection")
        return only[0] if len(only) == 1 else None

    def groups_of(self, doc):
        return [g for ref in (doc.refs("groups") if doc else []) if (g := self.all.get(ref)) and g.type == "group"]

    def over(self, doc):
        """All that says how an object looks, moves and sounds: its collection, then its groups, then itself."""
        return [d for d in (self.collection_of(doc), *self.groups_of(doc), doc) if d]


def files(root):
    """Every Markdown file in .assetcraft/, but for what's among the assets."""
    home = root / ".assetcraft"
    return sorted(p for p in home.rglob("*.md") if p.is_file() and p.relative_to(home).parts[0] != "assets")


def read(root):
    """All of the game's docs. One that can't be read is in `wrong`, and the rest still count."""
    docs = Docs(root)
    for path in files(root):
        text = path.read_text(encoding="utf-8")
        front = FRONT.match(text)
        if not front or not re.search(r"^assetcraft[ \t]*:", front[1], re.M):
            continue  # a Markdown file of some other kind
        try:
            data = yaml.safe_load(front[1])
        except yaml.YAMLError as e:
            mark = getattr(e, "problem_mark", None)
            docs.wrong.append((path, f"its frontmatter isn't YAML: {getattr(e, 'problem', None) or e}" + (f", in line {mark.line + 2}" if mark else "")))
            continue
        kind, id = data.get("assetcraft"), data.get("id")
        if kind not in FIELDS:
            docs.wrong.append((path, f"`assetcraft: {kind}` isn't one of {', '.join(FIELDS)}"))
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


def entry_of(doc, id, type=None):
    """Its entry for the asset with that ID. With a type, only one that could be it: a sound isn't the animation of that name."""
    return next((e for e in doc.assets if e["id"] == id and (not type or related(e.get("type"), type))), None) if doc else None


def related(a, b):
    return a == b or any(a in types and b in types for types in TYPES_OF.values())


def set_status(doc, id, type, status):
    """Write what an asset is now in its entry, or take that off it with None."""
    entry = entry_of(doc, id, type)
    n = doc.assets.index(entry)

    def change(text, node):
        item = [i for i in value_of(node, "assets")[1].value if value_of(i, "id")][n]
        have = value_of(item, "status")
        if have and status:
            return text[:have[1].start_mark.index] + status + text[have[1].end_mark.index:]
        if status:
            key, value = value_of(item, "type") or value_of(item, "id")
            if item.flow_style:
                return text[:value.end_mark.index] + f", status: {status}" + text[value.end_mark.index:]
            at = line_end(text, value.end_mark.index)
            return text[:at] + "\n" + " " * key.start_mark.column + f"status: {status}" + text[at:]
        if not have:
            return text
        start, end = have[0].start_mark.index, have[1].end_mark.index
        if item.flow_style:
            return re.sub(r",\s*\Z", "", text[:start]) + text[end:]
        # Its whole line. When it's the entry's first, the dash stays for the next one.
        after = line_end(text, end)
        if text[text.rfind("\n", 0, start) + 1:start].strip():
            return text[:start] + text[after:].lstrip("\n ")
        return text[:text.rfind("\n", 0, start) + 1] + text[after + 1:]

    write(doc, change, lambda data: entry_set(data["assets"], entry, status))


def entry_set(listed, entry, status):
    found = next(e for e in listed if e == entry)
    found.pop("status", None)
    if status:
        found["status"] = status


def add_entry(doc, id, type, status):
    """An asset that its doc doesn't have yet."""
    new = {"id": id, "type": type, "status": status}

    def change(text, node):
        have = value_of(node, "assets")
        if have and isinstance(have[1], yaml.SequenceNode) and have[1].value and not have[1].flow_style:
            last, dash = have[1].value[-1], " " * have[1].start_mark.column
            # A block's end is where what's after it starts, so go back to the end of the last thing in it.
            at = len(text[:last.end_mark.index].rstrip()) if last.end_mark.index < len(text) else len(text.rstrip())
            return text[:at] + f"\n{dash}- id: {id}\n{dash}  type: {type}\n{dash}  status: {status}" + text[at:]
        lines = f"assets:\n  - id: {id}\n    type: {type}\n    status: {status}\n"
        if not have:
            return text + ("" if text.endswith("\n") else "\n") + lines
        if have[1].value:  # a list in brackets
            at = have[1].end_mark.index - 1
            return text[:at].rstrip() + f", {{id: {id}, type: {type}, status: {status}}}" + text[at:]
        return text[:have[0].start_mark.index] + lines + text[line_end(text, have[1].end_mark.index) + 1:]

    write(doc, change, lambda data: data.__setitem__("assets", [*(data.get("assets") or []), new]))


def write(doc, change, same):
    """Make the change in the text, so that comments and layout stay, and check that it's the change that was meant."""
    before = doc.path.read_bytes()
    wanted = yaml.safe_load(FRONT.match(before.decode("utf-8"))[1])
    same(wanted)
    edited(doc.path, change)
    front = FRONT.match(doc.path.read_text(encoding="utf-8"))
    try:
        now = yaml.safe_load(front[1]) if front else None
    except yaml.YAMLError:
        now = None
    if now != wanted:
        doc.path.write_bytes(before)
        print(f"note: {doc.path} couldn't be changed without harming it, so write this in it: {wanted.get('assets') or wanted.get('objects')}", file=sys.stderr)
    else:
        doc.data = now


def new_doc(root, type, id, name=None, more=""):
    """Start a doc in the usual folder for its type. Its description is for someone who knows the game to write."""
    path = root / ".assetcraft" / FOLDERS[type] / f"{id}.md"
    if path.exists():
        sys.exit(f"{path.relative_to(root)} is there already, and isn't {type}:{id}.")
    path.parent.mkdir(parents=True, exist_ok=True)
    name = name or id.replace("-", " ").capitalize()
    path.write_text(f"---\nassetcraft: {type}\nid: {id}\nname: {yaml.safe_dump(name, width=1000).removesuffix('...' + chr(10)).strip()}\n"
                    f"description:\n{more}---\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------- what an asset is now

def working_on(root, object, id, kind):
    """Something new was made for this asset, so it's a draft, also if it was accepted before."""
    type = TYPES_OF[LOGGED.get(kind, kind)][0]
    doc = read(root).object(object)
    entry = entry_of(doc, id, type)
    if entry and entry.get("status") != "draft":
        set_status(doc, id, type, "draft")
        if entry.get("status") == "accepted":
            print(f"object:{object}#{id} is a draft again. The project keeps the accepted one until you accept another")


def settled(root, object, id, type):
    """It's accepted, so its doc says so. An object with no doc gets one, since that's the place for it."""
    docs = read(root)
    doc = docs.object(object)
    if not doc:
        path = root / ".assetcraft" / FOLDERS["object"] / f"{object}.md"
        if path.exists():
            return print(f"note: {path.relative_to(root)} can't be read as object:{object}, so it doesn't say that {id} is accepted. Run: assetcraft validate")
        path = new_doc(root, "object", object)
        print(f"its doc: {path.relative_to(root)}. Say in its description what it is")
        doc = read(root).object(object)
    if entry_of(doc, id, type):
        return set_status(doc, id, type, "accepted")
    if other := entry_of(doc, id):
        return print(f"note: object:{object}#{id} is {a(other.get('type'))} in {doc.path.relative_to(root)}, so this {type} isn't in it. "
                     f"Give it a name of its own, such as {id}-{type}")
    add_entry(doc, id, type, "accepted")


def thrown_away(root, object, id, kind, accepted):
    """Its drafts are gone. If it was accepted before, it's that again."""
    type = TYPES_OF[kind][0]
    doc = read(root).object(object)
    if entry := entry_of(doc, id, type):
        if entry.get("status") != ("accepted" if accepted else None):
            set_status(doc, id, type, "accepted" if accepted else None)


def a(word):
    return f"{'an' if str(word)[:1] in 'aeiou' else 'a'} {word}"
