"""Where what's published goes: the project's own folders, and buckets, as project.md says.

`destinations` there lists them. `export` and `manifest`, beside it, are the short way to say the one that's called `local`, which is the only one
that an asset, an object or a collection can have a place of its own in.
"""
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from .docs import ID
from .kept import LOCAL

FIELDS = ("id", "path", "manifest", "bucket", "endpoint", "region", "url", "public", "packs")
ONLY_BUCKETS = ("endpoint", "region", "url", "public", "packs")
FOLDER = "public/assets/{object}/{asset}"
BUCKET = re.compile(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]")


@dataclass(frozen=True)
class Destination:
    id: str
    path: str | None = None  # None: nothing says where, for `local`
    manifest: str | None = None
    bucket: str | None = None
    endpoint: str | None = None
    region: str | None = None
    url: str | None = None
    public: bool = False
    packs: bool = False


def listed(docs):
    said = docs.project.data.get("destinations") if docs.project else None
    return said if isinstance(said, list) else []


def destinations(docs):
    """Each one that's right, with `local` first, which is always there, since an asset can have a place of its own."""
    data = docs.project.data if docs.project else {}
    found = [Destination(**e) for n, e in enumerate(listed(docs)) if not list(wrong_with(docs, n, e))]
    export = data["export"] if isinstance(data.get("export"), str) else None
    local = next((d for d in found if d.id == LOCAL), None) or Destination(LOCAL, export, data.get("manifest"))
    return [local, *(d for d in found if d.id != LOCAL)]


def starting_path(docs, bucket):
    """What a `path` starts as. In a bucket, which can have several projects' files, that's with the name of this one."""
    if not bucket:
        return FOLDER
    name = re.sub(r"[^a-z0-9]+", "-", docs.project.name.lower()).strip("-") or "my-project"
    return f"{name}/{{object}}/{{asset}}"


def wrong_destinations(docs):
    """What's wrong with `destinations`."""
    said = docs.project.data.get("destinations")
    if not isinstance(said, list):
        yield "`destinations` is a list, each with an `id` and a `path`"
    for n, e in enumerate(listed(docs)):
        name = f"destination {e['id']}" if isinstance(e, dict) and isinstance(e.get("id"), str) else f"destination {n + 1}"
        yield from (f"{name}: {w}" for w in wrong_with(docs, n, e))


def wrong_with(docs, n, e):
    """What's wrong with one of them."""
    if not isinstance(e, dict):
        yield "it has an `id` and a `path`"
        return
    if odd := [str(k) for k in e if k not in FIELDS]:
        yield f"it has {', '.join(odd)}, which isn't one of {', '.join(FIELDS)}"
    for key, value in e.items():
        if key in ("public", "packs") and not isinstance(value, bool):
            yield f"`{key}` is true or false"
        elif key in FIELDS and key not in ("public", "packs") and (not isinstance(value, str) or not value.strip()):
            yield f"`{key}` is text"
    text = {k: v for k, v in e.items() if isinstance(v, str)}
    id, bucket, path, data = text.get("id", ""), "bucket" in e, text.get("path"), docs.project.data
    before = [o for o in listed(docs)[:n] if isinstance(o, dict)]
    if not ID.fullmatch(id):
        yield "its `id` is lowercase words joined by hyphens, such as cdn"
    elif id in [o.get("id") for o in before]:
        yield "there's another with that `id`"
    if id == LOCAL and bucket:
        yield f"{LOCAL} is the project's own folder, so give a bucket another `id`"
    if id == LOCAL and (both := [k for k in ("export", "manifest") if k in data]):
        yield f"`{both[0]}` in project.md says the same, so take that out"
    if "path" not in e:
        yield f"it needs a `path`. Add: path: {starting_path(docs, bucket)}"
    elif path:
        yield from wrong_path(path, bucket)
        if not bucket and (path in [o.get("path") for o in before if "bucket" not in o] or id != LOCAL and path == data.get("export")):
            yield "another one has the same `path`"
    if "manifest" in e and (e["manifest"] in [o.get("manifest") for o in before] or id != LOCAL and e["manifest"] == data.get("manifest")):
        yield "another one has the same `manifest`"
    if not bucket:
        if odd := [k for k in ONLY_BUCKETS if k in e]:
            yield f"`{odd[0]}` is only for a bucket, which also says its `bucket`"
        return
    if not BUCKET.fullmatch(text.get("bucket", "")):
        yield "`bucket` is the bucket's name, such as my-assets"
    if "endpoint" not in e and "region" not in e:
        yield "it needs an `endpoint`, such as https://nyc3.digitaloceanspaces.com, or for AWS its `region`"
    for key in ("endpoint", "url"):
        if key in text and not is_address(text[key]):
            yield f"`{key}` is an address, such as https://assets.example.com, with nothing after a ? or a #"
    if "manifest" in e and "url" not in e:
        yield "with a `manifest`, it needs the `url` that its files are loaded from"


def is_address(text):
    parts = urlsplit(text)
    return parts.scheme in ("http", "https") and bool(parts.hostname) and not (parts.query or parts.fragment or parts.username)


def wrong_path(path, bucket):
    marks = re.findall(r"\{(\w*)\}", path)
    if odd := [m for m in marks if m not in ("object", "asset")]:
        yield f"`path` has {{{odd[0]}}}, and only {{object}} and {{asset}} mean something in it"
    if left := [m for m in ("object", "asset") if m not in marks]:
        yield f"`path` needs {{{left[0]}}} in it, or several would go to one place"
    if bucket and (path.startswith("/") or path.endswith("/") or {"", ".", ".."} & set(path.split("/")) or "." in path.rpartition("/")[2]):
        yield "`path` in a bucket has no / at its start or its end, no .., and no ending such as .png, which is each file's own"
