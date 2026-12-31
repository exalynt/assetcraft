"""Finds assets by words, and says how much of a long list to print, so that a large project is as quick to read as a small one."""
import json
from collections import Counter

from ..animation.takes import kept_of
from ..canvas.shown import take_of
from ..game.made import labels, logged
from ..shared.files import drafts_in

SAID = ("text", "prompt", "lyrics", "does", "profile", "voice", "effect")  # what a step was asked for in words
ROOM = 150  # assets that a list prints, about. With no more than that, it's all of them
MOST, LEAST = 20, 3  # of one object, when it isn't
WIDE = 100  # characters of what was found


class Finder:
    """What there is to search of each asset. It reads each object's log once."""

    def __init__(self, root, words):
        self.root, self.phrase, self.logs = root, " ".join(words.split()).casefold(), {}
        self.words = self.phrase.split()

    def log_of(self, object):
        if object not in self.logs:
            folder = drafts_in(self.root) / object
            self.logs[object] = logged(folder), labels(folder)
        return self.logs[object]

    def steps(self, asset):
        """How it was made: what's published, and each draft with all that it was made from."""
        yield from (asset.published or {}).get("recipe", [])
        if asset.kind == "animation":
            for folder in (take_of(self.root, asset.name) if asset.drafts else None, kept_of(asset.name)):
                if folder and (folder / "settings.json").is_file():
                    yield json.loads((folder / "settings.json").read_text())
        log, _ = self.log_of(asset.object)
        todo, seen = [p.name for p in asset.drafts], set()
        while todo:
            if (name := todo.pop().rpartition("/")[2]) in seen or not (step := log.get(name)):
                continue
            seen.add(name)
            yield step
            before = step.get("from") or []
            todo += before if isinstance(before, list) else [before]

    def texts(self, asset):
        """What its doc says, what its versions are called, and the words it was made with, each once."""
        names = self.log_of(asset.object)[1]
        found = [(asset.entry or {}).get("description"), *(names.get(p.name) for p in asset.drafts)]
        found += [step.get(key) for step in self.steps(asset) for key in SAID]
        return list(dict.fromkeys(" ".join(t.split()) for t in found if isinstance(t, str)))

    def has(self, *texts):
        """Whether every word is in these, wherever it is."""
        said = "\n".join(t for t in texts if t).casefold()
        return all(w in said for w in self.words)

    # docqet:implements capability:find-asset
    def found(self, assets, *about):
        """Those that have every word, with what was found in each. `about` is what goes for all of them. Those with the words in a row come first."""
        hits = [(x, texts) for x in assets if self.has(x.name, x.type, *about, *(texts := self.texts(x)))]
        hits.sort(key=lambda hit: not any(self.phrase in t.casefold() for t in (hit[0].name, *hit[1])))
        return [(x, self.part(texts)) for x, texts in hits]

    def part(self, texts):
        """The text that has the most of the words, or what's around them in a long one."""
        best = max(texts, key=lambda t: (self.phrase in t.casefold(), sum(w in t.casefold() for w in self.words)), default="")
        at = min((n for w in (self.phrase, *self.words) if (n := best.casefold().find(w)) >= 0), default=None)
        if at is None:
            return None
        start = max(0, min(at - WIDE // 3, len(best) - WIDE))
        return ("..." if start else "") + best[start:start + WIDE] + ("..." if start + WIDE < len(best) else "")


def room_for(lists, everything=False):
    """How many to print of each of these lists of assets."""
    if everything or sum(map(len, lists)) <= ROOM:
        return None
    return min(MOST, max(LEAST, ROOM // len(lists)))


# docqet:implements rule:short-list-says-so
def few(assets, most):
    """Those to print, in their order: the ones that something is still to be done with go before those that are published."""
    if most is None or len(assets) <= most:
        return assets
    open = [x for x in assets if x.drafts or not x.published]
    chosen = {id(x) for x in [*open, *(x for x in assets if x.published and not x.drafts)][:most]}
    return [x for x in assets if id(x) in chosen]


def counted(assets):
    """How many there are of each type, and of each status when they aren't all the same."""
    types, statuses = Counter(x.type for x in assets), Counter(x.status for x in assets)
    said = ", ".join(f"{n} {type}" for type, n in types.most_common())
    return said + (f" ({', '.join(f'{n} {status}' for status, n in statuses.most_common())})" if len(statuses) > 1 else "")
