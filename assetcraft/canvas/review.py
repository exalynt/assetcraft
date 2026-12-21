"""Publishes what was picked in the canvas's review, and says what came of each."""
import json

from ..game.export import exports_of, waiting
from ..game.sources import home_of
from ..project.ready import BY_NAME, ORDER
from ..shared.docs import read


def picked(game, picks):
    """Each asset that's meant with what `assetcraft publish` calls the version, in the order they have to go. None when one of them isn't there."""
    assets, found = {a["id"]: a for a in game["assets"]}, []
    for pick in picks:
        asset = assets.get(pick.get("asset"))
        if not asset or not asset["hasDrafts"]:
            return None
        item = next((i for i in asset["items"] if i["draft"] and i["id"] == pick.get("item")), None)
        if not item and asset["kind"] not in BY_NAME:  # there's only one draft of those, and it can be one that's nothing to look at
            return None
        found.append((asset, item["pick"] if item else f"{asset['object']}/{asset['name']}"))
    return sorted(found, key=lambda f: ORDER.index(f[0]["kind"]))


def publish(run, root, game, picks):
    """One by one, so that one that can't be published doesn't keep the others from it. It says when each begins, and what came of it."""
    for asset, what in picked(game, picks):
        yield {"asset": asset["id"], "doing": True}
        line = ("publish", what, "--kind", asset["kind"])
        said = run(*line)
        kept = ""
        if not said["ok"]:
            # Often it's only the project's copy that can't be replaced. Without that, whatever else is wrong is still wrong.
            kept, said = said["said"], run(*line, "--no-export")
        about = {"asset": asset["id"], "ok": said["ok"]}
        yield about | (copies(root, asset, kept) if said["ok"] else {"said": said["said"]})


def copies(root, asset, kept=""):
    """Where the project's copies of a published asset are, and those that aren't what's published: `changed` when it was assetcraft's own, and changed
    there since, or `taken` when it never was. `said` is what's wrong when it isn't about any one of them."""
    record = json.loads((home_of(root, asset["object"], asset["kind"], asset["name"]) / "source.json").read_text())
    docs = read(root)
    now, had = exports_of(root, docs, record)["to"], record.get("exported", {})
    left = {to: "changed" if to in had else "taken" for to, says in now.items() if says == "changed"}
    said = "" if left else kept.split("\nNothing was published")[0] or waiting(docs, record) or ""
    return {"to": [to for to, says in now.items() if says == "same"], "left": left, "said": said}
