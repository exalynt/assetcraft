"""Gives a doc's frontmatter other values and leaves everything else in it as it was: the comments, the layout, and the order.

It's told all that the frontmatter should say, and changes only what doesn't say that yet. What's in a list is known by what it says, so that one that's
moved, or put in between, takes its own lines and comments along.
"""
import textwrap

import yaml

from .docs import line_end, true_end, value_of, with_field, write

LINES = ("packs", "assets", "states", "script")  # lists whose things have a line for each setting, when there's none in it yet to go by
WIDE = 110  # letters in a line of text, from which on it's folded


def write_data(doc, new):
    """Have the doc say this. Returns whether that went well, as `write` does."""
    def same(data):
        data.clear()
        data.update(new)
    return write(doc, lambda text, _: rewritten(text, new), same)


def rewritten(text, new):
    return changed(text, (), yaml.safe_load(text), new)


# ---------------------------------------------------------------- values, as they're written

def flow(value):
    """In one line, as in {shows: object:toad#croak, after: 300}."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{flow(k)}: {flow(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return f"[{', '.join(map(flow, value))}]"
    if isinstance(value, str):
        return value if plain(f"{{a: [{value}]}}", {"a": [value]}) else quoted(value)
    if isinstance(value, float):
        return f"{value:g}"
    return "null" if value is None else str(value).lower() if isinstance(value, bool) else str(value)


def plain(text, says):
    """Whether it's read as what it should say. Text in quotes always is, so they're only for what needs them."""
    try:
        return yaml.safe_load(text) == says
    except yaml.YAMLError:
        return False


def quoted(text):
    return yaml.safe_dump(text, default_style='"', width=float("inf"), allow_unicode=True).strip()


def scalar(value, column):
    """After a key that has a line of its own. Long text goes on in the next lines, from this column."""
    if not isinstance(value, str):
        return flow(value)
    if len(value) > WIDE and value == " ".join(value.split()):
        lines = textwrap.wrap(value, WIDE, break_long_words=False, break_on_hyphens=False)
        return ">-" + "".join(f"\n{' ' * column}{line}" for line in lines)
    return value if "\n" not in value and plain(f"a: {value}\n", {"a": value}) else quoted(value)


def after_key(key, value, column):
    """What comes after a key's colon, when the key is in this column."""
    if isinstance(value, list) and value and all(isinstance(v, dict) for v in value):
        return "".join(f"\n{item(v, column + 2, key in LINES)}" for v in value)
    return f" {scalar(value, column + 2)}"


def item(value, column, lines):
    """One thing in a list, with its dash in this column."""
    dash = " " * column + "- "
    if not lines or not isinstance(value, dict) or not value:
        return dash + flow(value)
    return dash + f"\n{' ' * (column + 2)}".join(f"{flow(k)}:{after_key(k, v, column + 2)}" for k, v in value.items())


# ---------------------------------------------------------------- finding what's there

def at(text, path):
    """The YAML node that these keys and places lead to."""
    node = yaml.compose(text)
    for step in path:
        node = value_of(node, step)[1] if isinstance(node, yaml.MappingNode) else node.value[step]
    return node


def flows(text, path):
    """Whether this is in brackets, or in anything that is."""
    return any(getattr(at(text, path[:n]), "flow_style", False) for n in range(len(path) + 1))


def changed(text, path, old, new):
    """The text with this value there, in place of the old one."""
    if old == new and type(old) is type(new):
        return text
    if isinstance(old, dict) and isinstance(new, dict) and old and new:
        before = None
        for key, value in new.items():
            text = changed(text, (*path, key), old[key], value) if key in old else with_key(text, path, key, value, before)
            before = key
        for key in old:
            if key not in new:
                text = with_field(text, at(text, path), key, None)
        return text
    if isinstance(old, list) and isinstance(new, list) and old and new:
        return with_items(text, path, old, new)
    return with_value(text, path, new)


def with_value(text, path, new):
    """All of a value replaced."""
    node = at(text, path)
    if isinstance(path[-1], int) or flows(text, path[:-1]):
        return text[:node.start_mark.index] + flow(new) + text[true_end(text, node):]
    key, value = value_of(at(text, path[:-1]), path[-1])
    colon = text.index(":", key.end_mark.index) + 1
    end = max(colon, true_end(text, value))
    noted = isinstance(new, str) and text[end:line_end(text, end)].strip()  # a comment would be taken for more of a folded text
    return text[:colon] + (f" {flow(new)}" if noted else after_key(path[-1], new, key.start_mark.column)) + text[end:]


def with_key(text, path, key, value, before):
    """One more key, after this one, or before all of them."""
    node = at(text, path)
    if flows(text, path):
        said = f"{flow(key)}: {flow(value)}"
        if before is None:
            return text[:(start := node.value[0][0].start_mark.index)] + f"{said}, " + text[start:]
        end = true_end(text, value_of(node, before)[1])
        return text[:end] + f", {said}" + text[end:]
    first = node.value[0][0].start_mark
    said = f"{flow(key)}:{after_key(key, value, first.column)}"
    if before is None:
        return text[:first.index] + said + "\n" + " " * first.column + text[first.index:]
    have = value_of(node, before)
    end = line_end(text, max(have[0].end_mark.index, true_end(text, have[1])))
    return text[:end] + "\n" + " " * first.column + said + text[end:]


# ---------------------------------------------------------------- lists

def matched(old, new):
    """Which of the old ones each of the new ones is, by its place, or None. What says the same is the same one, then what has the same name."""
    found, left = [None] * len(new), list(range(len(old)))

    def take(same):
        for n, value in enumerate(new):
            if found[n] is None and (i := next((i for i in left if same(i, n, value)), None)) is not None:
                found[n] = i
                left.remove(i)
    take(lambda i, n, value: i == n and old[i] == value)
    take(lambda i, n, value: old[i] == value)
    take(lambda i, n, value: name_of(value) is not None and name_of(old[i]) == name_of(value))
    if len(old) == len(new):
        take(lambda i, n, value: i == n)
    return found


def name_of(value):
    return (value.get("id") or value.get("shows") or tuple(value)) if isinstance(value, dict) else None


def with_items(text, path, old, new):
    """A list with other things in it, or in another order."""
    found = matched(old, new)
    if found != list(range(len(old))):
        node = at(text, path)
        texts = parts_of(text, node)
        if texts is None:
            return with_value(text, path, new)
        start, parts, end = texts
        if flows(text, path):
            text = text[:start] + ", ".join(flow(v) if i is None else parts[i] for v, i in zip(new, found)) + text[end:]
        else:
            lines = any(isinstance(n, yaml.MappingNode) and not n.flow_style for n in node.value)
            column = node.start_mark.column
            text = text[:start] + "\n".join(item(v, column, lines) if i is None else parts[i] for v, i in zip(new, found)) + text[end:]
    for n, (value, i) in enumerate(zip(new, found)):
        text = changed(text, (*path, n), value if i is None else old[i], value)
    return text


def parts_of(text, node):
    """Where the things in a list start, the text of each, and where they end. A comment above one is a part of it."""
    if node.flow_style:
        places = [(n.start_mark.index, true_end(text, n)) for n in node.value]
        return places[0][0], [text[a:b] for a, b in places], places[-1][1]
    start = text.rfind("\n", 0, node.start_mark.index) + 1
    if text[start:node.start_mark.index].strip():
        return None  # it starts in the middle of a line, as a list in a list can
    while start and (above := text[text.rfind("\n", 0, start - 1) + 1:start]).strip().startswith("#"):
        start -= len(above)
    first, parts = start, []
    for one in node.value:
        end = line_end(text, max(one.start_mark.index, true_end(text, one)))
        parts.append(text[start:end])
        start = end + 1
    return first, parts, start - 1
