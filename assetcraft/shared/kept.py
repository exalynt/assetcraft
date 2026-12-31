"""How the project's .assetcraft/sources/ is laid out: the record of each published asset, and the files it's made from.

Nothing else knows, so whatever reads or writes one goes through here. Each asset has a folder, <object>/<kind>/<asset>/, with its record in source.json.
"""
import json
import shutil

from .files import sources_in

RECORD = "source.json"


def home_of(root, object, kind, what):
    """The folder with what one asset is made from."""
    return sources_in(root) / object / kind / what


def home_by(root, record):
    """The same, by its record."""
    object, what = record["name"].split("/")
    return home_of(root, object, record["kind"], what)


def homes(root, object, kind, having=RECORD):
    """The folder of each asset of a kind that has this file in it, of one object or of all."""
    return [p.parent for p in sorted(sources_in(root).glob(f"{object or '*'}/{kind}/*/{having}"))]


def record_file(root, object, kind, what):
    return home_of(root, object, kind, what) / RECORD


def record_at(root, object, kind, what):
    """What's written down of one asset, or None when nothing is kept of it."""
    path = record_file(root, object, kind, what)
    return json.loads(path.read_text()) if path.is_file() else None


def records(root, object=None, kind=None):
    """What's written down of each asset, of one object or of all, and of one kind or of all."""
    return [json.loads(p.read_text()) for p in sorted(sources_in(root).glob(f"{object or '*'}/{kind or '*'}/*/{RECORD}"))]


def source_file(root, record, name):
    """Where a file that it's made from is, by its name in the record."""
    return home_by(root, record) / name


def codes_in(root):
    """Every effect's code that's kept with something."""
    return sources_in(root).glob("*/*/*/**/*.js")


def naming(root):
    """The files that can name other assets."""
    return [p for name in ("settings.json", RECORD, "*.yaml", "*.yml") for p in sources_in(root).rglob(name)]


def write_in(folder, record):
    """Put a record with its files, before they go in their place."""
    (folder / RECORD).write_text(json.dumps(record, indent=1) + "\n")


def write_record(root, record):
    """Change what's written down of an asset that has its place already."""
    write_in(home_by(root, record), record)


def put(new, place):
    """A folder in the place of another, whole."""
    place.parent.mkdir(parents=True, exist_ok=True)
    if place.exists():
        shutil.rmtree(place)
    shutil.move(new, place)


def drop(place):
    """Take out all that's kept of an asset, and the folders that are empty without it."""
    shutil.rmtree(place)
    for folder in (place.parent, place.parent.parent):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
