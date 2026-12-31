"""One picture for an agent to look at: every version of an asset with each of its frames, a state or a scene moment by moment, or a whole object's assets.

All of it is as large as fits, by a whole number, with the empty room around it left out, and with the numbers that the other commands take. Nothing
in the project is changed, and the picture is only on this computer."""
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

from ..animation.export import GREY
from ..canvas.game import assets_in
from ..canvas.shown import REST
from ..game.made import by_label
from ..scenes.preview import Painter, moments_of
from ..scenes.scene import the_scene, worked_out
from ..scenes.states import all_states
from ..shared.files import HOME, NAME, repo
from ..shared.sizes import SCENES, SIZES
from ..sound.heard import heard_in, said
from ..sound.samples import read
from .assets import all_of

PAGE = 1536  # pixels each way, which is about as much as an agent sees without it being made smaller
GAP, LINE, LABEL = 6, 12, 72  # between two pictures, a line of text, and the least room that what's over a picture gets
ZOOMS = (12, 10, 8, 6, 5, 4, 3, 2, 1, 1 / 2, 1 / 3, 1 / 4, 1 / 6)
AROUND = 3  # pixels of empty room that's kept
FRAMES = 24  # of one version, and fewer when there are many versions
DARK, INK, SOFT, RED = (24, 32, 46), (30, 34, 42), (105, 110, 120), (190, 30, 30)
MOST = max(SIZES[-1], *(w for w, _ in SCENES))  # as wide as anything finished gets. What's larger is what a model drew, to be made into pixels
LATE = 30  # ms that a sound can be off before anybody hears it
FIRST = ("sprite", "animation", "ui", "backdrop", "effect")  # what shows best what an object is


class Cell:
    """One picture on the page: what's over it, and the place of its corner, as positions are counted."""

    def __init__(self, picture, over, cue="", corner=(0, 0), spot=None):
        self.picture, self.over, self.cue, self.corner, self.spot = picture, over, cue, corner, spot


# ---------------------------------------------------------------- what's on it

def few(what, most):
    """No more than so many of them, from first to last."""
    return what if len(what) <= most else [what[round(i * (len(what) - 1) / (most - 1))] for i in range(most)]


# docqet:tradeoff tradeoff:close-look-skips-frames
def telling(steps, most):
    """No more than so many frames, from first to last, and always each that has a cue, since that's what they're looked at for."""
    cued = {n for n, (_, _, _, cues) in steps if cues}
    rest = [s for s in steps if s[0] not in cued]
    room = max(0, most - len(cued))
    kept = cued | {n for n, _ in (few(rest, room) if room > 1 else rest[:room])}
    return [s for s in steps if s[0] in kept]


def cut(sheet, p, cell):
    x, y = cell % p["cols"] * p["w"], cell // p["cols"] * p["h"]
    return sheet.crop((x, y, x + p["w"], y + p["h"]))


def steps_in(item):
    """Each frame of a version: its number, its place in the sheet, for how long it's shown, and the cues that come with it."""
    p, out, at = item["picture"], [], 0
    numbers = item.get("numbers") or range(len(p["steps"]))
    for n, (cell, ms) in enumerate(p["steps"]):
        lasts = ms - REST if not p["loop"] and n == len(p["steps"]) - 1 else ms  # without the pause that the canvas puts there
        out.append((numbers[n], cell, lasts, [cue for cue, t in item.get("cues", {}).items() if at <= t < at + lasts]))
        at += lasts
    return out


def cells_of(root, item, most, frame=None, under=None, first=0, spots=None):
    """The pictures of one version. `under` is what an overlay is on, `first` where the frames of one of its versions start, and `spots` a followed place."""
    p, sheet = item["picture"], Image.open(root / item["file"]).convert("RGBA")
    if not p["steps"]:
        return [Cell(cut(sheet, p | {"cols": 1}, 0), "")]
    below = under and len(under["picture"]["steps"]) == len(p["steps"]) and under["picture"]
    body = below and Image.open(root / under["file"]).convert("RGBA")
    steps = steps_in(item)
    if below:  # an overlay's frames go by the numbers of what it's on
        steps = [(number, cell, ms, cues) for (_, cell, ms, _), (number, _, _, cues) in zip(steps, steps_in(under))]
    steps = list(enumerate(steps))
    if frame is not None:
        steps = [s for s in steps if s[1][0] == frame]
    out = []
    for n, (number, cell, ms, cues) in telling(steps, most):
        picture = cut(sheet, p, cell + first)
        if below:
            back = Image.new("RGBA", picture.size)
            back.paste(cut(body, below, below["steps"][n][0]), ((p["w"] - below["w"]) // 2, (p["h"] - below["h"]) // 2))
            picture = Image.alpha_composite(back, picture)
        spot = spots[cell] if spots and cell < len(spots) else None
        out.append(Cell(picture, f"frame {number}, {ms} ms", ", ".join(cues), spot=spot and (spot["x"], spot["y"])))
    return out


def told(item):
    """What there is to say of one version, over its frames."""
    p = item["picture"]
    if not p["steps"]:
        return f"{p['w']}x{p['h']}"
    steps = steps_in(item)
    return f"{len(steps)} frames of {p['w']}x{p['h']}, {sum(ms for _, _, ms, _ in steps)} ms, {'over and over' if p['loop'] else 'once'}"


def which(item):
    return "draft" if item["draft"] else "published"


def called(item, asset):
    """What a version is said to be over its picture: a draft by its label, which commands take as <object>/<asset>@<label>."""
    if "label" in item:
        return f"draft {item['label']}" + (f", from {item['from']}" if "from" in item else "")
    return which(item) + ("" if asset and item["name"] == asset["name"] else " " + item["name"])


def groups_of(root, asset, all, a):
    """The versions of one asset, each with its title and its pictures, and what isn't in the picture."""
    items = [i for i in asset["items"] if "picture" in i and not (a.published and i["draft"])]
    if a.file:
        items = [i for i in items if a.file in (i["file"], i.get("pick"))] or items
    if asset["kind"] == "overlay":
        return worn(root, asset, all, items, a)
    out = []
    for i in items:
        cells = cells_of(root, i, max(6, min(FRAMES, 96 // len(items))), a.frame)
        if cells:
            out.append((f"{called(i, asset)}: {told(i)}", cells))
    return out, []


def worn(root, asset, all, items, a):
    """An overlay on what it goes with: with one of those, each of its versions, and else the last version on each."""
    def body(on, draft):
        found = [i for x in all if x["object"] == asset["object"] and x["name"] == on and x["kind"] != "overlay" for i in x["items"] if "picture" in i]
        return next((i for i in found if i["draft"] == draft), found[0] if found else None)
    out, notes = [], []
    if points := asset.get("points"):
        state = "published" if a.published or "draft" not in points else "draft"
        moves = {on: spots for on, spots in points.get(state, {}).items() if a.on in (None, on) and body(on, state == "draft")}
        for on, spots in moves.items():
            out.append((f"{state}: where it is on {on}", cells_of(root, body(on, state == "draft"), 24 if len(moves) == 1 else 8, a.frame, spots=spots)))
        return out, notes
    if any(i["draft"] for i in items) and not a.published:
        items = [i for i in items if i["draft"]]  # one for each animation, so with both there'd be too many
    items = [i for i in items if a.on in (None, i.get("on"))]
    for i in items:
        p = i["picture"]
        rows = -(-(max((cell for cell, _ in p["steps"]), default=0) + 1) // p["cols"])
        count = max(1, p["rows"] // rows)
        for n in range(count) if len(items) == 1 else [count - 1]:
            cells = cells_of(root, i, 24 if len(items) == 1 else 8, a.frame, body(i.get("on"), i["draft"]), n * rows * p["cols"])
            out.append((f"{which(i)}: " + (f"version {n + 1} of {count} " if count > 1 else "") + f"on {i.get('on')}", cells))
    if len(items) > 1:
        notes.append(f"only its last version, on each of these. For all of it on one: --on {items[0]['on']}")
    return out, notes


def moments(root, one, a):
    """A state or a scene, as it plays."""
    scene = worked_out(root, one, "published" if a.published else "newest")
    if scene["wrong"]:
        sys.exit("\n".join([f"{one.ref} can't be played:", *(f"  {w}" for w in scene["wrong"])]))
    script, pieces = scene.get("script"), scene.get("pieces")
    tracks, length = (script["tracks"], script["length"]) if script else (scene["still"], 2000)
    if a.at and (late := [t for t in a.at if t >= length]):
        sys.exit(f"It's {length} ms long, so there's no moment at {late[0]}.")
    corner = (0, 0)
    if pieces:  # places in a state are in the first piece's own frame, wherever that is
        lead = next(t for t in tracks if "piece" not in t)
        corner = tuple(-(lead["points"][0][i + 1] + pieces[0]["by"][i]) for i in (0, 1))
    painter, cells = Painter(root, scene["size"]), []
    for t in sorted(set(a.at or moments_of(scene))):
        cues = [cue for p in pieces or [] for cue, at in p.get("cues", {}).items() if at == t]
        starts = [text.split(" on ")[0].rpartition("#")[2] for at, text in script["says"] if at == t and t] if script else []
        cue, picture = ", ".join(dict.fromkeys([*cues, *starts])), painter.at(tracks, t, (0, 0, 0, 0))
        if a.at or cue or not cells or picture.tobytes() != cells[-1].picture.tobytes():  # it looks as it did until then
            cells.append(Cell(picture, f"{t} ms", cue, corner))
    drawings = f", its first piece in {len(pieces[0]['numbers'])} drawings" if pieces and pieces[0].get("numbers") else ""
    groups = [(f"{one.ref}, {'published' if a.published else 'newest'}: {length} ms{drawings}", cells)]
    if pieces:  # a scene ends at its sides
        cropped(groups)
    return groups, [*timing(root, one, scene), *(f"note: {n}" for n in scene["notes"])]


# docqet:implements capability:check-sound-timing
def timing(root, one, scene):
    """When each sound of a state is really heard, beside the cues of what it goes with."""
    pieces = scene.get("pieces") or []
    cues = [(f"{pieces[0]['shows'].rpartition('#')[2]}.{cue}", at) for cue, at in pieces[0].get("cues", {}).items()] if pieces else []
    for p in pieces:
        if not p["sound"] or "file" not in p or not (found := heard_in(root / p["file"])):
            continue
        starts, loudest = p["comes"] + found["starts"], p["comes"] + found["loudest"]
        yield f"{p['key']} comes at {p['comes']} ms, is first heard at {starts}, and is loudest at {loudest}"
        if not cues:
            continue
        cue, at = min(cues, key=lambda c: abs(c[1] - loudest))
        if LATE < abs(loudest - at) <= 300:
            off = f"  that's {abs(loudest - at)} ms {'after' if loudest > at else 'before'} {cue}. "
            if (early := found["loudest"] - at) > 0:  # nothing comes before the state starts
                yield f"{off}Even at the state's start it's {early} ms late, so if it should be loudest right then, its own first {early} ms have to go: " \
                      f"assetcraft cut {p['file']} --from {early}"
                yield f"  and then, with that version: assetcraft scene tune {one.name} {p['key']}.after='{f'{cue} - {at}' if at else cue}'"
                continue
            after = f"{cue} - {found['loudest']}" if found["loudest"] else cue
            yield f"{off}If it should be loudest right then: assetcraft scene tune {one.name} {p['key']}.after='{after}'"


def overview(assets):
    """Every asset of an object once, as its newest version is at the moment that says most of it."""
    for x in assets:
        found = [i for i in x["items"] if "picture" in i and i["picture"]["w"] <= MOST]
        if x["kind"] == "overlay" or not found:
            continue
        yield x, next((i for i in reversed(found) if i["draft"]), found[0])


def one_frame(root, asset, item):
    """The frame of its first cue, or else the one that's least like how it starts. An effect starts from nothing, so it's one of the first that has most."""
    p, steps, sheet = item["picture"], item["picture"]["steps"], Image.open(root / item["file"]).convert("RGBA")
    if not steps:
        return cut(sheet, p | {"cols": 1}, 0)
    if cued := [cell for _, cell, _, cues in steps_in(item) if cues]:
        return cut(sheet, p, cued[0])
    frames = [cut(sheet, p, cell) for cell, _ in steps]
    if asset["type"] == "effect":
        return max(frames, key=lambda f: sum(f.getchannel("A").histogram()[128:]))
    return max(frames, key=lambda f: sum(ImageChops.difference(f, frames[0]).convert("L").histogram()[24:]))


# ---------------------------------------------------------------- the page

def cropped(groups):
    """The same without the empty room that all pictures of one size have around them."""
    boxes = {}
    for c in (c for _, cells in groups for c in cells):
        box = c.picture.getchannel("A").point(lambda v: 255 * (v > 8)).getbbox()
        if c.spot:
            x, y = c.spot
            box = (min(box[0], x), min(box[1], y), max(box[2], x + 1), max(box[3], y + 1)) if box else (x, y, x + 1, y + 1)
        if box:
            had = boxes.get(c.picture.size, box)
            boxes[c.picture.size] = (min(had[0], box[0]), min(had[1], box[1]), max(had[2], box[2]), max(had[3], box[3]))
    for c in (c for _, cells in groups for c in cells):
        if box := boxes.get(c.picture.size):
            w, h = c.picture.size
            x, y = max(0, box[0] - AROUND), max(0, box[1] - AROUND)
            c.picture = c.picture.crop((x, y, min(w, box[2] + AROUND), min(h, box[3] + AROUND)))
            c.corner = (c.corner[0] + x, c.corner[1] + y)


def placed(groups, zoom):
    """Where everything goes at this size, on as many pages as it takes, and how large each is then."""
    pages, y = [([], [])], GAP
    for title, cells in groups:
        rows, x = [[]], GAP
        for c in cells:
            w, h = (max(1, round(side * zoom)) for side in c.picture.size)
            room = max(w, LABEL, 6 * len(c.over))
            if x > GAP and x + room + GAP > PAGE:
                rows, x = [*rows, []], GAP
            rows[-1].append((c, x, w, h, room))
            x += room + GAP
        for n, row in enumerate(rows):
            over = (LINE + 4 if n == 0 else 0) + LINE * (1 + any(c.cue for c, *_ in row)) + 2
            high = over + max(h for _, _, _, h, _ in row)
            if pages[-1][0] and y + high > PAGE:
                pages, y = [*pages, ([], [])], GAP
            where, sizes = pages[-1]
            if n == 0:
                where.append((title, GAP, y))
                sizes.append((6 * len(title) + 2 * GAP, 0))
            where += [(c, x, y + over, w, h) for c, x, w, h, _ in row]
            sizes.append((max(x + room for _, x, _, _, room in row) + GAP, y + high + GAP))
            y += high + GAP
        y += GAP
    return [(where, max(w for w, _ in sizes), max(h for _, h in sizes)) for where, sizes in pages]


def fits(pages):
    return len(pages) == 1 and pages[0][1] <= PAGE and pages[0][2] <= PAGE


def pages_of(groups, back, grid=False, mark=None):
    """On one page as large as it fits. What's finished is never made smaller than it is, and goes on another page instead."""
    wide = max(c.picture.width for _, cells in groups for c in cells)
    zooms = [z for z in ZOOMS if z >= 1 or wide > MOST]
    zoom = next((z for z in zooms if fits(placed(groups, z))), zooms[-1])
    return [drawn(*page, zoom, back, grid, mark) for page in placed(groups, zoom)], zoom


def drawn(where, wide, high, zoom, back, grid, mark):
    page = Image.new("RGB", (math.ceil(wide), math.ceil(high)), "white")
    draw = ImageDraw.Draw(page)
    for what, x, y, *size in where:
        if isinstance(what, str):
            draw.text((x, y), what, fill=INK)
            continue
        w, h = size
        cue, most = what.cue, max(w, LABEL) // 6
        lines = [(what.over, SOFT), *([(cue if len(cue) <= most else cue[:most - 2] + "...", RED)] if cue else [])]
        for n, (text, color) in enumerate(reversed(lines)):
            draw.text((x, y - LINE * (n + 1) - 1), text, fill=color)
        picture = what.picture.resize((w, h), Image.NEAREST if zoom >= 1 else Image.BOX)
        under = Image.new("RGBA", (w, h), back)
        under.alpha_composite(picture)
        page.paste(under.convert("RGB"), (x, y))
        if grid:
            lines_on(draw, what, x, y, w, h, zoom)
        for spot, color in ((what.spot, (255, 0, 200)), (mark, (255, 40, 40))):
            if spot:
                cross(draw, x + (spot[0] - what.corner[0] + 0.5) * zoom, y + (spot[1] - what.corner[1] + 0.5) * zoom, color)
        if what.cue:
            draw.rectangle((x - 1, y - 1, x + w, y + h), outline=RED)
    return page


# docqet:implements rule:close-look-numbers-can-be-used
# docqet:gap gap:moved-view-shifts-places
def lines_on(draw, cell, x, y, w, h, zoom):
    """A line at every tenth pixel, with its number as a command takes it."""
    every = next(e for e in (10, 20, 50, 100, 1000) if e * zoom >= 24)
    (left, top), (across, down) = cell.corner, cell.picture.size
    for n in range(math.ceil(left / every) * every, left + across, every):
        at = x + (n - left) * zoom
        draw.line((at, y, at, y + h - 1), fill=(255, 255, 255) if n else (255, 220, 0))
        draw.text((at + 2, y), str(n), fill=(255, 220, 0), stroke_width=1, stroke_fill="black")
    for n in range(math.ceil(top / every) * every, top + down, every):
        at = y + (n - top) * zoom
        draw.line((x, at, x + w - 1, at), fill=(255, 255, 255) if n else (255, 220, 0))
        draw.text((x + 2, at), str(n), fill=(255, 220, 0), stroke_width=1, stroke_fill="black")


def cross(draw, x, y, color):
    for width, fill in ((5, "white"), (2, color)):
        draw.line((x - 9, y, x + 9, y), fill=fill, width=width)
        draw.line((x, y - 9, x, y + 9), fill=fill, width=width)


def waves(root, items):
    """Sounds over one ruler of time, with when each is first heard and when it's loudest."""
    sounds = [(i, *read(root / i["file"]), heard_in(root / i["file"])) for i in items]
    longest = max(len(sound) / rate for _, sound, rate, _ in sounds)
    wide, high = 1200, 110
    page = Image.new("RGB", (wide + 2 * GAP, len(sounds) * (high + 3 * LINE) + GAP), "white")
    draw = ImageDraw.Draw(page)
    every = next((ms for ms in (50, 100, 200, 500, 1000, 5000, 10000, 30000) if longest * 1000 / ms <= 16), 60000)
    for n, (item, sound, rate, found) in enumerate(sounds):
        y, tall = GAP + n * (high + 3 * LINE), abs(sound).max(1)
        draw.text((GAP, y), f"{called(item, None)}: {len(sound) / rate:.2f} s, {said(found)}", fill=INK)
        y += LINE + 4
        draw.rectangle((GAP, y, GAP + wide, y + high), fill=(238, 240, 244))
        for x in range(wide):
            part = tall[int(x / wide * longest * rate):max(int((x + 1) / wide * longest * rate), int(x / wide * longest * rate) + 1)]
            if len(part):
                half = float(part.max()) / max(float(tall.max()), 1e-6) * (high / 2 - 2)
                draw.line((GAP + x, y + high / 2 - half, GAP + x, y + high / 2 + half), fill=(70, 100, 160))
        for ms in range(0, int(longest * 1000) + 1, every):
            x = GAP + ms / 1000 / longest * wide
            draw.line((x, y + high, x, y + high + 3), fill=SOFT)
            draw.text((x + 2, y + high + 1), str(ms), fill=SOFT)
        for key in ("starts", "loudest") if found else ():
            x = GAP + found[key] / 1000 / longest * wide
            draw.line((x, y, x, y + high), fill=RED)
    return page


# ---------------------------------------------------------------- which it is

# docqet:implements capability:look-closely
def look(a):
    root = repo()
    docs, objects = all_of(root)
    a.file = None
    if "@" in a.what and NAME.fullmatch(a.what.partition("@")[0]):  # a version by its label
        a.what = str(by_label(root, *a.what.partition("@")[::2]).path)
    if (path := Path(a.what)).suffix and path.is_file() and path.resolve().is_relative_to(root):
        a.file = path.resolve().relative_to(root).as_posix()
        object, name = asset_with(root, docs, objects, a.file)
    else:
        kind, _, rest = a.what.rpartition(":")
        object, _, name = rest.replace("#", "/").partition("/")
        if kind == "scene":
            return written(a, root, f"scene-{rest}", *moments(root, the_scene(docs, rest), a), DARK)
        if kind == "collection" or a.what == "project":
            return whole(a, root, docs, objects, kind and (docs.all.get(a.what) or sys.exit(f"There's no {a.what}.")))
    if object not in [o.id for o in objects]:
        sys.exit(f"There's no object:{object}. There is: {', '.join(o.id for o in objects) or 'none'}.")
    assets = assets_in(root, objects, docs, {object})
    if not name:
        return whole_object(a, root, object, assets)
    found = [x for x in assets if x["name"] == name]
    if not found and (state := all_states(docs).get(f"{object}/{name}")):
        return written(a, root, f"{object}-{name}", *moments(root, state, a), DARK)
    if not found:
        sys.exit(f"There's no {object}/{name}. `assetcraft show {object}` has its assets and its states.")
    groups, notes, sounds = [], [], []
    for x in found:
        more, said_too = groups_of(root, x, assets, a)
        groups, notes = groups + more, notes + said_too
        sounds += [i for i in x["items"] if "sound" in i and not (a.published and i["draft"]) and a.file in (None, i["file"], i.get("pick"))]
    if groups:
        if all(len(cells) == 1 and not cells[0].over for _, cells in groups):  # stills go beside each other, and their titles over them
            for title, [cell] in groups:
                cell.over = title
            groups = [(f"{object}/{name}", [cell for _, [cell] in groups])]
        cropped(groups)
        effect = any(x["type"] == "effect" for x in found)
        written(a, root, f"{object}-{name}", groups, notes, DARK if effect else GREY)
    if sounds:
        path = file_for(a, root, f"{object}-{name}" + ("-sound" if groups else ""))
        waves(root, sounds).save(path)
        for i in sounds:
            print(f"{called(i, None)}:", said(heard_in(root / i["file"])))
        print("look at:", path)
    if not groups and not sounds:
        sys.exit(f"{object}/{name} has no frame {a.frame}." if a.frame is not None else f"There's nothing of {object}/{name} here to look at.")


def asset_with(root, docs, objects, file):
    """Whose version a file is."""
    for x in assets_in(root, objects, docs):
        if any(file in (i["file"], i.get("pick")) for i in x["items"]):
            return x["object"], x["name"]
    for x in (x for o in objects for x in o.assets):  # one that goes with it, such as an animation's moving preview
        if root / file in x.drafts:
            return x.object, x.id
    sys.exit(f"{file} isn't a version of an asset. `assetcraft list` has what there is.")


def whole_object(a, root, object, assets):
    cells = [Cell(one_frame(root, x, i), x["name"], "" if not i["draft"] else "draft") for x, i in overview(assets)]
    if not cells:
        sys.exit(f"There's nothing of {object} here to look at.")
    alone(cells)
    left = [x["name"] for x in assets if x["name"] not in [c.over for c in cells]]
    written(a, root, object, [(f"object:{object}, one frame of each", cells)], [f"not in it: {', '.join(left)}"] if left else [])


def whole(a, root, docs, objects, collection):
    """What each object looks like, beside the others and at the same size."""
    wanted = [o for o in objects if not collection or collection in docs.collections_of(o.doc)]
    cells = []
    for o in wanted:
        assets = assets_in(root, objects, docs, {o.id})
        seen = sorted(overview(assets), key=lambda s: (not s[0]["listed"], FIRST.index(s[0]["type"]) if s[0]["type"] in FIRST else len(FIRST)))
        if seen:
            cells.append(Cell(one_frame(root, *seen[0]), o.id, "draft" if seen[0][1]["draft"] else ""))
    if not cells:
        sys.exit("There's nothing in it here to look at.")
    alone(cells)
    written(a, root, a.what.replace(":", "-"), [(f"{a.what}, one picture of each object", cells)], [])


def alone(cells):
    """These aren't lined up with each other, so each loses its own empty room."""
    for c in cells:
        cropped([("", [c])])


def file_for(a, root, name):
    folder = a.out or HOME / "previews"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{root.name}-{name}-look.png"


def written(a, root, name, groups, notes, back=GREY):
    """Save the page, and say what's on it."""
    pages, zoom = pages_of(groups, (*back, 255), a.grid or a.frame is not None, a.mark)
    for line in (*(title for title, _ in groups), *notes):
        print(line)
    for n, page in enumerate(pages, 1):
        path = file_for(a, root, name if n == 1 else f"{name}-{n}")
        page.save(path)
        print("look at:", path, f"{zoom} times as large" if zoom > 1 else "at its true size" if zoom == 1 else f"{round(1 / zoom)} times smaller")
