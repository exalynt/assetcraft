"""Sets a project up for assetcraft."""
import re
from pathlib import Path

from ..game.export import EXAMPLE
from ..shared.docs import files, new_doc, read
from ..shared.files import game_here, ignore_drafts, repo
from .manifest import EXAMPLE as MANIFEST

# What can be said of everything in the project. It's all optional, so it starts as comments.
MORE = f"""# Any of these that say something, without the #:
# theme: a sleepy bog that's up to something. Funny and a little creepy, never scary
# look: fat, round shapes with dark outlines, 2 to 3 shades each
# colors: art/palette.png
# move: long, lazy waits, then one sudden snap
# sound: mud, skin, reeds and air
# music: slow and plucky, with bass clarinet and wood blocks, about 80 bpm
# never: blood, neon, anything sleek
# Where the project loads what's published from. Without it, that stays in .assetcraft/published/:
# export: {EXAMPLE}
# One file with the frames, times and spots of all of it, for the project's code:
# manifest: {MANIFEST}
# More places for it, such as a bucket of your own at any S3-compatible provider:
# destinations:
#   - id: cdn
#     bucket: my-assets
#     endpoint: https://nyc3.digitaloceanspaces.com
#     url: https://assets.example.com
#     path: MINE/{{object}}/{{asset}}
"""


def init(a):
    if a.here and game_here():  # which `repo` says when it's outside of a repository
        Path(".assetcraft").mkdir(exist_ok=True)
    root = repo()
    ignore_drafts(root)
    docs = read(root)
    if docs.project:
        print("its project file:", docs.project.path.relative_to(root))
    else:
        name = a.name or re.sub(r"[-_]+", " ", root.name).strip().capitalize()
        more = MORE.replace("MINE", re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "my-project")
        print("its project file:", new_doc(root, "project", None, name, more).relative_to(root))
        print("  Say in it what the project is, and how everything in it should look and sound. An agent can draft it, with assetcraft-organize")
    docs = read(root)
    if plain := [p for p in files(root) if p not in {d.path for d in docs.all.values()} | {p for p, _ in docs.wrong}]:
        print("not docs yet, since they have no frontmatter:", ", ".join(str(p.relative_to(root)) for p in plain))
