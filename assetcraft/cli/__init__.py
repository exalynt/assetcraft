"""Sends `assetcraft <command> ...` to the file here that reads its line, which has the same name.

Each of those only says what can be asked for, and calls what does the work: pictures/, animation/, effects/, sound/, game/, project/, scenes/, canvas/
or install/.
"""
import os
import sys
from importlib import import_module

# Help that isn't shown in a terminal, as when an agent reads it, is as wide as the help's tables are written. A terminal keeps its own width.
if not sys.stdout.isatty():
    os.environ.setdefault("TERMINAL_WIDTH", "160")

INSTALL = ("install", "update", "remove", "check", "agents", "version")
# The commands with a file of their own, and what the help says of each. The others are in root.py.
OWN = {
    "animate": "move a sprite with Wan, time it, touch it up and export it",
    "effect": "find, preview and export pixelfx's ready-made effects",
    "draw": "run the project's own code that draws its art, and keep the code with what it makes",
    "recolor": "give a picture's colors others, an outline, or a place on its frame's bottom edge",
    "parts": "move the parts of one picture on joints, by poses you write, without a GPU",
    "overlay": "put your own art on a character, so it moves with its animations",
    "sequence": "put sprites, animations, effects and loose parts on one timeline",
    "scene": "look at a part of the project with its objects in it, and say where they stand",
    "backdrop": "make a background repeat sideways, and watch its layers go by",
    "ui": "a button's states, panels that stretch, and a shine, from one drawing",
    "damage": "damage a still sprite in stages, and say where it broke",
    "add": "take in a finished picture or sheet that was made somewhere else",
    "loop": "make music or ambience repeat without a gap",
    "cut": "keep a part of a sound, such as one word of a line, as another version of it",
    "level": "say how loud sounds are, or make a copy louder or quieter",
    "filter": "change how a sound sounds, a robot's voice, a radio's, a cave's, or layer beeps, a whir or a hum on it",
    "balance": "how loud the project's sounds are beside each other, wherever they're played",
    "look": "one enlarged picture of an asset, a state, a scene or an object, for an agent to look at",
    "canvas": "see all of the project's assets beside each other, in the browser",
    "link": "a link to something on the running canvas, for an agent to give the user",
    "label": "call a version of an asset by what makes it different",
    "publish": "settle on a version of an asset, and clear the others away",
    "export": "copy what's published to where the project loads it",
    "pull": "get published files that aren't on this computer from where they went",
    "clean": "throw drafts away, and clear what ComfyUI keeps",
    "delete": "take an asset, a state, a scene or a whole object out of the project for good",
}


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    if name in INSTALL:  # before anything that isn't in Python's standard library, so it works even when the rest has broken
        from .install import main
        return main()
    from ..install.skills import stale
    # The skills are copies, so say when they're from another assetcraft than the one they run.
    if name not in ("", "-h", "--help", "status") and (run := stale()):
        print(f"assetcraft: the skills installed are from another version of assetcraft. Run: {run}", file=sys.stderr)
    if name not in OWN:
        from .root import main
        return told(main)
    del sys.argv[1]
    sys.argv[0] = f"assetcraft {name}"
    main = import_module(f".{name}", __name__).main
    return main() if name == "canvas" else told(main)  # what changes while it runs is the page's to show


def told(main):
    """Whatever made a new version of an asset ends with the link to it on the canvas, for the user, but where the line is JSON."""
    from ..canvas.link import drafts_now, tell_made
    before = drafts_now()
    try:
        main()
    except SystemExit as e:
        if e.code not in (0, None):
            raise
    if "--json" not in sys.argv:
        tell_made(before)
