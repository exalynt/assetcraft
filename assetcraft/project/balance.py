"""The sound balance: how loud each sound is beside the others, as its entry in its object's doc says. It knows nothing about what a sound is for."""
import re
import sys

from ..shared.docs import SOUNDS, add_entry
from ..shared.files import repo
from ..shared.rewrite import write_data
from .assets import all_of

SAID = re.compile(r"(?:object:)?([a-z0-9-]+)[/#]([a-z0-9-]+)=(\d*\.?\d+)")


def volume_said(text):
    """The name of a sound and how loud it's to be, from what's typed."""
    m = SAID.fullmatch(text)
    if not m or float(m[3]) > 1:
        raise ValueError(f"{text} isn't a sound and its volume from 0 to 1, such as toad/croak=0.5")
    return f"{m[1]}/{m[2]}", float(m[3])


# docqet:implements capability:balance-sounds
def balance(a):
    root = repo()
    docs, objects = all_of(root)
    sounds = {x.name: x for o in objects for x in o.assets if x.type in SOUNDS}
    if not a.sounds:
        return say_all(sounds.values())
    wanted = dict(a.sounds)
    for name in wanted:
        if name not in sounds:
            sys.exit(f"There's no sound called {name}. There is: {', '.join(sounds) or 'none'}.")
        if not docs.object(object := sounds[name].object):
            sys.exit(f"object:{object} has no doc, which is where this is written. To start it: assetcraft new object:{object} '{{description: ...}}'")
    write_all(docs, [(sounds[name], volume) for name, volume in wanted.items()])
    for name, volume in wanted.items():
        print(f"{name}: {volume:g}")


def say_all(sounds):
    for x in sounds:
        print(f"{x.name:<32} {x.type:<6} {x.volume:g}")
    if not sounds:
        print("There are no sounds yet.")


def write_all(docs, wanted):
    """All of them, or none when one of the docs can't be changed."""
    before = {doc.path: doc.path.read_bytes() for x, _ in wanted if (doc := docs.object(x.object))}
    for doc in [docs.object(id) for id in dict.fromkeys(x.object for x, _ in wanted)]:
        if not write_one(doc, {x.id: (x, volume) for x, volume in wanted if x.object == doc.id}):
            for path, was in before.items():
                path.write_bytes(was)
            sys.exit("Nothing was written.")


def write_one(doc, wanted):
    """What one object's doc says of its sounds. At 1 it says nothing, since that's how it is without."""
    for x, volume in wanted.values():
        if not x.entry and volume != 1:
            add_entry(doc, x.id, x.type)
    listed = [{k: v for k, v in e.items() if k != "volume"} | ({"volume": volume} if (volume := wanted[e["id"]][1]) != 1 else {})
              if isinstance(e, dict) and e.get("id") in wanted and e.get("type") in SOUNDS else e for e in doc.data.get("assets") or []]
    return write_data(doc, doc.data | {"assets": listed}) if listed else True
