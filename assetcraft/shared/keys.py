"""The keys of a bucket: from the environment, or else as `assetcraft login` saved them on this computer.

They're never in a file of the project's. What's saved is in a file that only this user can read, by the bucket and where it is, since the `id` that a
project gives it is only that project's: another one's `cdn` is another bucket.

Only Python's standard library.
"""
import json
import os
import tempfile
from dataclasses import dataclass, field

from .files import HOME

SAVED = HOME / "keys.json"


class NoKeys(Exception):
    """There are none that can be used, in words."""


@dataclass(frozen=True)
class Keys:
    id: str
    secret: str = field(repr=False)
    token: str | None = field(default=None, repr=False)  # with the ones that only last a while


def names_of(where):
    """The environment variables for a destination, by its ID: the two that there have to be, and the one for a session's token."""
    start = f"ASSETCRAFT_{where.upper().replace('-', '_')}"
    return f"{start}_ACCESS_KEY_ID", f"{start}_SECRET_ACCESS_KEY", f"{start}_SESSION_TOKEN"


def in_environment(where):
    """Those in the environment, or None. Half of them is a mistake, and no reason to take others."""
    names = names_of(where)
    id, secret, token = (os.environ.get(name, "").strip() for name in names)
    if not id and not secret:
        return None
    if not id or not secret:
        raise NoKeys(f"{names[bool(id)]} isn't set, and {names[not id]} is")
    return Keys(id, secret, token or None)


def saved():
    try:
        return json.loads(SAVED.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError:
        raise NoKeys(f"{SAVED} can't be read. Delete it, and log in again") from None


def place_of(dest):
    """What a bucket is called there."""
    return f"{(dest.endpoint or f'aws {dest.region}').rstrip('/')} {dest.bucket}"


def keys_of(dest):
    """The keys of a destination, or None."""
    if keys := in_environment(dest.id):
        return keys
    its = saved().get(place_of(dest))
    return Keys(its["id"], its["secret"]) if its else None


def missing(dest):
    return f"there are no keys for it here. The user can run `assetcraft login {dest.id}`, or set {' and '.join(names_of(dest.id)[:2])}"


# docqet:implements rule:storage-keys-never-in-the-project
def save(dest, keys):
    """Save them, or with None, take out what's saved. Returns whether there was anything."""
    all = saved()
    had = all.pop(place_of(dest), None)
    if keys:
        all[place_of(dest)] = {"id": keys.id, "secret": keys.secret}
    elif not had:
        return False
    SAVED.parent.mkdir(parents=True, exist_ok=True)
    new, name = tempfile.mkstemp(dir=SAVED.parent, prefix="keys-")  # which only this user can read, from the start
    with os.fdopen(new, "w", encoding="utf-8") as f:
        f.write(json.dumps(all, indent=1) + "\n")
    os.replace(name, SAVED)
    return bool(had)
