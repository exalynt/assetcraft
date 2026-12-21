"""A pond to play scenes in, with a toad and a frog as the canvas has them, for the tests that only call functions."""
from pathlib import Path

from assetcraft.canvas.shown import REST
from assetcraft.scenes.moving import place_at
from assetcraft.scenes.timeline import played
from assetcraft.shared.docs import Doc

TOAD, FROG = {"shows": "object:toad#idle", "at": [50, 100]}, {"shows": "object:frog#idle", "at": [150, 100]}


def asset(object, name, steps=(), loop=False, size=64, type="animation", kind=None, draft=True, **more):
    """One as the canvas has it, with a frame's ms for each step."""
    steps = [[n, ms] for n, ms in enumerate(steps)]
    if steps and not loop:
        steps[-1][1] += REST
    picture = {"w": size, "h": size, "cols": max(1, len(steps)), "rows": 1, "steps": steps, "loop": loop}
    extra = {k: more.pop(k) for k in ("points",) if k in more}
    item = {"id": f"{object}/{name}@1", "name": name, "draft": draft, "file": f"{object}/{name}.webp", "stamp": "1", "picture": picture, **more}
    return {"id": f"{object}/{name}/{type}", "object": object, "name": name, "type": type, "kind": kind or type, "items": [item], **extra}


def sound(object, name, seconds):
    return {"id": f"{object}/{name}/sfx", "object": object, "name": name, "type": "sfx", "kind": "sfx", "items": [
        {"id": f"{name}@1", "name": name, "draft": True, "file": f"{name}.mp3", "stamp": "1", "sound": {"seconds": seconds}}]}


def worn(object, moves, versions=3):
    """An overlay, whose versions are one under the other in each animation's sheet."""
    one = asset(object, "mud", [100] * 4)
    items = [{**one["items"][0], "on": move, "file": f"{object}/{move}-mud.webp", "picture": {**one["items"][0]["picture"], "rows": versions}}
             for move in moves]
    return {**one, "kind": "overlay", "items": items}


STOCK = [
    *(asset(who, "idle", [100] * 4, loop=True) for who in ("toad", "frog")),
    *(asset(who, "hop", [100] * 4, cues={"land": 300}) for who in ("toad", "frog")),
    asset("toad", "walk", [100] * 4, loop=True),
    asset("toad", "sign", type="sprite"),
    asset("toad", "splash", [50] * 4, type="effect", origin=[32, 40], own=[0, 0, 64, 64]),
    asset("toad", "glow", [50] * 4, loop=True, type="effect", origin=[32, 32], own=[0, 0, 64, 64]),
    asset("toad", "belly", kind="overlay", points={"draft": {"hop": [{"x": 10 + n, "y": 20, "turn": 0, "seen": 1} for n in range(4)]}}),
    *({**asset("toad", name), "items": [], "cues": ["land"]} for name in ("leap", "tail")),
    sound("toad", "croak", 0.5), worn("toad", ["idle", "hop"]),
]


def scene(script=None, objects=(TOAD, FROG), **more):
    data = {"assetcraft": "scene", "id": "pond", "size": [200, 100], "objects": list(objects), **({"script": script} if script else {})}
    mode, over, stock, states = more.pop("mode", "newest"), more.pop("over", None), more.pop("stock", STOCK), more.pop("states", {})
    return played(Path("/not/here"), Doc(Path("pond.md"), "scene", data | more), stock, states, mode, over)


def starts(played, who=None):
    """When each asset comes on."""
    return [(t["asset"].split("/")[1], t["at"]) for t in played["script"]["tracks"] if t["owner"] == who]


def tracks(played, name):
    return [t for t in played["script"]["tracks"] if t["asset"].split("/")[1] == name]


def point_at(track, t):
    return list(place_at(track, t)[:2])
